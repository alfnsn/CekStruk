import csv
import io

KOLOM_STRUK = [
    "berkas",
    "subtotal",
    "diskon",
    "layanan",
    "pajak",
    "pembulatan",
    "total",
    "disetujui_pada",
    "catatan",
]
KOLOM_ITEM = ["berkas", "nama", "qty", "harga", "diskon"]


def _aman(nilai):
    return nilai.lstrip("=+-@\t\r ") if isinstance(nilai, str) else nilai


def _tulis(kolom, baris, pemisah):
    keluaran = io.StringIO()
    tulis = csv.DictWriter(keluaran, fieldnames=kolom, delimiter=pemisah, extrasaction="ignore")
    tulis.writeheader()
    tulis.writerows({k: _aman(v) for k, v in b.items()} for b in baris)
    return keluaran.getvalue().encode("utf-8-sig")


def csv_struk(arsip, pemisah=","):
    baris = [
        {
            **a["struk"].model_dump(),
            "berkas": a["berkas"],
            "disetujui_pada": a["disetujui_pada"],
            "catatan": "; ".join(a["masalah"]) or "hitungan cocok",
        }
        for a in arsip
        if a.get("disetujui_pada")
    ]
    return _tulis(KOLOM_STRUK, baris, pemisah)


def csv_item(arsip, pemisah=","):
    baris = [
        {**i.model_dump(), "berkas": a["berkas"]}
        for a in arsip
        if a.get("disetujui_pada")
        for i in a["struk"].item
    ]
    return _tulis(KOLOM_ITEM, baris, pemisah)
