import re
from collections import defaultdict

from struk.model import Item, Struk
from struk.rupiah import ke_rupiah


def _isi(baris):
    return " ".join(k["text"] for k in baris["words"] if not k["is_key"]).strip()


def _kunci(baris):
    return " ".join(k["text"] for k in baris["words"] if k["is_key"]).lower()


def _angka(teks):
    cocok = re.search(r"\d+(?:[.,]\d+)?", teks)
    return float(cocok.group().replace(",", ".")) if cocok else None


def _item_dari_grup(grup):
    utama = defaultdict(list)
    anak = defaultdict(list)
    for baris in grup:
        nama = baris["category"].removeprefix("menu.")
        tujuan = anak if nama.startswith("sub_") else utama
        tujuan[nama.removeprefix("sub_")].append(_isi(baris))

    hasil = []
    if utama["nm"] and utama["price"]:
        harga = ke_rupiah(utama["price"][0])
        if harga is not None:
            hasil.append(
                Item(
                    nama=" ".join(utama["nm"]),
                    qty=_angka(utama["cnt"][0]) if utama["cnt"] else None,
                    harga=harga,
                    diskon=sum(abs(ke_rupiah(d) or 0) for d in utama["discountprice"]),
                )
            )
    if len(anak["nm"]) == len(anak["price"]):
        for nama, teks in zip(anak["nm"], anak["price"]):
            harga = ke_rupiah(teks)
            if harga:
                hasil.append(Item(nama=nama, harga=harga))
    return hasil


def ke_struk(label):
    grup = defaultdict(list)
    nilai = defaultdict(list)
    pembulatan = 0
    for baris in label["valid_line"]:
        kategori = baris["category"].replace("subtotal.", "sub_total.")
        if kategori.startswith("menu."):
            grup[baris["group_id"]].append(baris)
            continue
        angka = ke_rupiah(_isi(baris))
        if angka is None:
            continue
        if kategori in ("sub_total.etc", "total.total_etc"):
            kunci = _kunci(baris)
            if ("round" in kunci or "bulat" in kunci) and "before" not in kunci:
                pembulatan += angka
            continue
        nilai[kategori].append(angka)

    def satu(nama):
        return nilai[nama][-1] if nilai[nama] else None

    return Struk(
        item=[i for baris in grup.values() for i in _item_dari_grup(baris)],
        subtotal=satu("sub_total.subtotal_price"),
        diskon=sum(abs(n) for n in nilai["sub_total.discount_price"]),
        layanan=sum(nilai["sub_total.service_price"] + nilai["sub_total.othersvc_price"]),
        pajak=sum(nilai["sub_total.tax_price"]),
        pembulatan=pembulatan,
        total=satu("total.total_price"),
    )
