def periksa_struk(
    item,
    subtotal,
    pajak,
    total,
    diskon=0,
    layanan=0,
    pembulatan=0,
    toleransi=1,
):
    masalah = []
    bagian = set()

    def catat(pesan, *kolom):
        masalah.append(pesan)
        bagian.update(kolom)

    def sama(a, b):
        return abs(a - b) <= toleransi

    if not item:
        catat("item tidak terbaca", "item")
    if total is None:
        catat("total tidak terbaca", "total")
    if masalah:
        return {"perlu_review": True, "masalah": masalah, "bagian": sorted(bagian)}

    pajak = pajak or 0
    tambahan = layanan + pembulatan
    diskon_item = sum(i.get("diskon", 0) for i in item)
    if diskon_item == diskon:
        diskon_item = 0
    jumlah = sum(i["harga"] for i in item) - diskon_item

    subtotal_sudah_diskon = False
    if subtotal is None:
        dasar = jumlah
    else:
        dasar = subtotal
        subtotal_sudah_diskon = bool(diskon) and sama(jumlah - diskon, subtotal)
        harga_termasuk_pajak = pajak and sama(jumlah - diskon + tambahan, total)
        if not (sama(jumlah, subtotal) or subtotal_sudah_diskon or harga_termasuk_pajak):
            catat(f"jumlah item {jumlah} tidak sama dengan subtotal {subtotal}", "item", "subtotal")

    potongan = 0 if subtotal_sudah_diskon else diskon
    hitungan = dasar - potongan + tambahan + pajak
    if not (sama(hitungan, total) or (pajak and sama(hitungan - pajak, total))):
        rumus = "jumlah item" if subtotal is None else "subtotal"
        kolom = ["item" if subtotal is None else "subtotal", "total"]
        for tanda, nama, nilai in [
            ("-", "diskon", potongan),
            ("+", "layanan", layanan),
            ("+", "pajak", pajak),
            ("+", "pembulatan", pembulatan),
        ]:
            if nilai:
                rumus += f" {tanda} {nama}"
                kolom.append(nama)
        catat(f"{rumus} {hitungan} tidak sama dengan total {total}", *kolom)

    return {"perlu_review": bool(masalah), "masalah": masalah, "bagian": sorted(bagian)}


def periksa(struk):
    return periksa_struk(**struk.model_dump())
