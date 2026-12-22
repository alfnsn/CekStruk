from struk.ekspor import csv_item, csv_struk
from struk.model import Item, Struk


def catatan(berkas, disetujui, nama="KOPI"):
    return {
        "berkas": berkas,
        "struk": Struk(item=[Item(nama=nama, qty=1, harga=18000)], total=18000),
        "disetujui_pada": "2026-12-22 10:00" if disetujui else None,
        "masalah": [],
    }


def test_hanya_yang_disetujui():
    arsip = [catatan("a.jpg", True), catatan("b.jpg", False)]
    for isi in (csv_struk(arsip), csv_item(arsip)):
        teks = isi.decode("utf-8-sig")
        assert "a.jpg" in teks
        assert "b.jpg" not in teks


def test_nama_tidak_dibaca_sebagai_rumus():
    teks = csv_item([catatan("a.jpg", True, nama="=*MEDIUM*=")], ";").decode("utf-8-sig")
    assert teks.splitlines()[1] == "a.jpg;*MEDIUM*=;1.0;18000;0"
