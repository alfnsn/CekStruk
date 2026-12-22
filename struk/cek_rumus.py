import argparse

from struk.data import muat
from struk.periksa import periksa


def rumus_awal(struk, toleransi=1):
    jumlah = sum(i.harga for i in struk.item)
    subtotal = jumlah if struk.subtotal is None else struk.subtotal
    return abs(jumlah - subtotal) <= toleransi and abs(subtotal + struk.pajak - struk.total) <= toleransi


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["latih", "validasi"], default="latih")
    a = p.parse_args()
    label = [s for _, _, s, _ in muat(a.split) if s.item and s.total is not None]
    print(f"{len(label)} label lengkap")
    print("lolos rumus awal    ", sum(rumus_awal(s) for s in label))
    print("lolos rumus sekarang", sum(not periksa(s)["perlu_review"] for s in label))
