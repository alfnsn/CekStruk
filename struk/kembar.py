import argparse

import cv2
import numpy as np

from struk.data import AKAR


def sidik(path):
    abu = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    abu = cv2.resize(abu, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)
    frekuensi = cv2.dct(abu)[:8, :8].ravel()[1:]
    return frekuensi > np.median(frekuensi)


def kembaran(nomor_acuan, split="latih", batas=3):
    semua = {p.stem: sidik(p) for p in sorted((AKAR / split).glob("*.png"))}
    acuan = [semua[n] for n in nomor_acuan]
    return {n for n, s in semua.items() if any((s != a).sum() <= batas for a in acuan)}


def cari(split, acuan="latih", batas=3):
    daftar = [(p.stem, sidik(p)) for p in sorted((AKAR / acuan).glob("*.png"))]
    for p in sorted((AKAR / split).glob("*.png")):
        a = sidik(p)
        for nomor, b in daftar:
            if (a != b).sum() <= batas:
                yield p.stem, nomor


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["validasi", "uji"], default="validasi")
    a = p.parse_args()
    for split in ("latih", a.split):
        if not (AKAR / split).exists():
            raise SystemExit(f"Data {split} belum ada. Jalankan: python -m struk.data --split {split}")
    pasangan = list(cari(a.split))
    for kiri, kanan in pasangan:
        print(f"{a.split}/{kiri} = latih/{kanan}")
    print(f"{len({k for k, _ in pasangan})} foto {a.split} juga ada di data latih")
