from struk.gemini import StrukTercetak, ke_struk as dari_gemini
from struk.label import ke_struk as dari_label
from struk.metrik import nilai_satu, rangkum
from struk.model import Item, Struk


def baris(kategori, teks, grup=1, kunci=""):
    kata = [{"text": k, "is_key": 1} for k in kunci.split()]
    kata += [{"text": k, "is_key": 0} for k in teks.split()]
    return {"category": kategori, "group_id": grup, "words": kata}


def test_label_cord():
    struk = dari_label(
        {
            "valid_line": [
                baris("menu.cnt", "2x"),
                baris("menu.nm", "ES TEH"),
                baris("menu.price", "10.000"),
                baris("menu.discountprice", "-1,000", kunci="DISC"),
                baris("menu.nm", "KOPI", grup=2),
                baris("menu.price", "15.000", grup=2),
                baris("menu.sub_nm", "EXTRA SHOT", grup=2),
                baris("menu.sub_price", "5.000", grup=2),
                baris("sub_total.subtotal_price", "29.000", kunci="SUBTOTAL"),
                baris("sub_total.etc", "-3", kunci="Rounding"),
                baris("sub_total.etc", "29.003", kunci="Before Rounding"),
                baris("total.total_price", "28.997", kunci="TOTAL"),
            ]
        }
    )
    assert [(i.nama, i.harga, i.diskon) for i in struk.item] == [
        ("ES TEH", 10000, 1000),
        ("KOPI", 15000, 0),
        ("EXTRA SHOT", 5000, 0),
    ]
    assert (struk.subtotal, struk.pembulatan, struk.total) == (29000, -3, 28997)


def test_jawaban_gemini():
    cetak = StrukTercetak.model_validate_json(
        '{"item": [{"nama": "KOPI", "qty": "2x", "harga": "36.000", "diskon": "-6,000"}],'
        ' "subtotal": "30.000", "pajak": null, "total": "Rp 30.000"}'
    )
    struk = dari_gemini(cetak)
    assert struk.item == [Item(nama="KOPI", qty=2, harga=36000, diskon=6000)]
    assert (struk.subtotal, struk.pajak, struk.total) == (30000, 0, 30000)


def test_metrik():
    label = Struk(item=[Item(nama="KOPI SUSU", harga=18000), Item(nama="ROTI", harga=10000)], total=28000)
    benar = label.model_copy(deep=True)
    salah = Struk(item=[Item(nama="KOPI 5USU", harga=18000)], total=28000)
    lolos = Struk(item=[Item(nama="KOPI SUSU", harga=28000)], total=28000)

    r = rangkum([nilai_satu(t, label) for t in (benar, salah, lolos)])
    assert r["total_benar"] == 1
    assert r["item_precision"] == 3 / 4
    assert r["item_recall"] == 3 / 6
    assert (r["salah_baca"], r["salah_baca_ditandai"]) == (2, 1)
    assert (r["benar"], r["benar_ditandai"]) == (1, 0)
