from struk.aturan import kategori, susun_baris, urai
from struk.ocr import Kata


def test_kategori():
    assert kategori("SUB TOTAL 12,000") == "subtotal"
    assert kategori("GRAND TOTAL") == "total_akhir"
    assert kategori("T0TAL 34.500") == "total"
    assert kategori("Service Charge 9,525") == "layanan"
    assert kategori("CHANGE DUE 40.000") == "kembali"
    assert kategori("TAX10% 107.100") == "pajak"
    assert kategori("1 SC/P SUPER SUPREME 47,273") is None


def test_struk_dengan_pajak():
    struk = urai(
        [
            "CHICKEN KATSU 1 12,727",
            "TORI NASU HASAMI AGE 1 10,000",
            "SUB. TOTAL 22,727",
            "RESTAURANT TAX 2,273",
            "GRAND TOTAL 25,000",
        ]
    )
    assert [(i.nama, i.harga) for i in struk.item] == [
        ("CHICKEN KATSU", 12727),
        ("TORI NASU HASAMI AGE", 10000),
    ]
    assert struk.item[0].qty == 1
    assert (struk.subtotal, struk.pajak, struk.total) == (22727, 2273, 25000)


def test_diskon_menempel_ke_item():
    struk = urai(["PIS COK KEJU 11,500", "DISC ITEM -20.000%", "AMOUNT -2,300", "TOTAL 9,200"])
    assert struk.item[0].diskon == 2300
    assert struk.total == 9200


def test_nama_di_baris_atas():
    struk = urai(["THAI ICED TEA", "1 @22.000 22.000", "TOTAL 22.000"])
    assert [(i.nama, i.qty, i.harga) for i in struk.item] == [("THAI ICED TEA", 1, 22000)]


def test_kode_barang_bukan_harga():
    struk = urai(["1001-Choco Bun", "22.000 x1 22.000", "Total. 22.000"])
    assert [(i.nama, i.harga) for i in struk.item] == [("1001-Choco Bun", 22000)]


def test_total_pertama_jadi_subtotal():
    struk = urai(["BASO TAHU 1 43.636 43.636", "TOTAL 43.636", "TAX 10.00 % 4.364", "GRAND TOTAL 48.000"])
    assert (struk.subtotal, struk.pajak, struk.total) == (43636, 4364, 48000)


def test_susun_baris_miring():
    kata = [
        Kata("TOTAL", 10, 80, 101, 20, 1),
        Kata("25,000", 200, 280, 107, 20, 1),
        Kata("CASH", 10, 70, 131, 20, 1),
        Kata("50,000", 200, 280, 137, 20, 1),
    ]
    assert susun_baris(kata) == ["TOTAL 25,000", "CASH 50,000"]


def test_susun_baris_kertas_melengkung():
    kata = [
        Kata("TOTAL", 10, 80, 100, 20, 1, 0.1),
        Kata("25,000", 200, 280, 119, 20, 1, 0.1),
        Kata("CASH", 10, 70, 120, 20, 1, 0.1),
        Kata("50,000", 200, 280, 139, 20, 1, 0.1),
    ]
    assert susun_baris(kata) == ["TOTAL 25,000", "CASH 50,000"]


def test_nama_mirip_kata_kunci_tetap_item():
    struk = urai(["1 PORK TENDER (L) 72,000", "TAKE AWAY CHARGE 1,000", "SUBTOTAL 73,000", "TOTAL 73,000"])
    assert [i.harga for i in struk.item] == [72000, 1000]
