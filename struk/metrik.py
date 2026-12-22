import re
from collections import Counter

from rapidfuzz import fuzz

from struk.periksa import periksa

MIRIP = 80


def _polos(nama):
    return re.sub(r"[^a-z0-9]", "", nama.lower())


def cocokkan_item(tebakan, label):
    pasangan = sorted(
        (
            (fuzz.ratio(_polos(t.nama), _polos(l.nama)), i, j)
            for i, t in enumerate(tebakan)
            for j, l in enumerate(label)
            if t.harga == l.harga
        ),
        reverse=True,
    )
    dipakai_t, dipakai_l = set(), set()
    for skor, i, j in pasangan:
        if skor >= MIRIP and i not in dipakai_t and j not in dipakai_l:
            dipakai_t.add(i)
            dipakai_l.add(j)
    return len(dipakai_t)


def _harga(item):
    return Counter(i.harga for i in item if i.harga)


def angka_benar(tebakan, label):
    return (
        tebakan.total == label.total
        and tebakan.pajak == label.pajak
        and _harga(tebakan.item) == _harga(label.item)
    )


def nilai_satu(tebakan, label):
    hasil = periksa(tebakan)
    return {
        "total_benar": tebakan.total == label.total,
        "angka_benar": angka_benar(tebakan, label),
        "item_cocok": cocokkan_item(tebakan.item, label.item),
        "item_tebakan": len(tebakan.item),
        "item_label": len(label.item),
        "perlu_review": hasil["perlu_review"],
        "masalah": hasil["masalah"],
    }


def _bagi(a, b):
    return a / b if b else 0.0


def rangkum(baris):
    cocok = sum(b["item_cocok"] for b in baris)
    salah = [b for b in baris if not b["angka_benar"]]
    benar = [b for b in baris if b["angka_benar"]]
    salah_total = [b for b in baris if not b["total_benar"]]
    return {
        "jumlah_struk": len(baris),
        "total_benar": _bagi(sum(b["total_benar"] for b in baris), len(baris)),
        "item_precision": _bagi(cocok, sum(b["item_tebakan"] for b in baris)),
        "item_recall": _bagi(cocok, sum(b["item_label"] for b in baris)),
        "salah_baca": len(salah),
        "salah_baca_ditandai": sum(b["perlu_review"] for b in salah),
        "total_salah": len(salah_total),
        "total_salah_ditandai": sum(b["perlu_review"] for b in salah_total),
        "benar": len(benar),
        "benar_ditandai": sum(b["perlu_review"] for b in benar),
    }
