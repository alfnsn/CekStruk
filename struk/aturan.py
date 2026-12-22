import re

from rapidfuzz import fuzz

from struk.model import Item, Struk
from struk.rupiah import ke_rupiah

QTY_KALI_SATUAN = re.compile(r"\W*[\d.,]+\s*[xX×@][\sxX×@]*[\d.,]+\W*")
UANG = re.compile(
    r"(?<!\d)(?<!\d[.,])[-(]?\d{1,4}(?:[.,]\s?\d{3})+(?:[.,]\d{2})?(?![\dZz])(?!\s?%)(?:\s?[-)])?"
    r"|(?<!\d)(?<!\d[.,])\d{4,7}(?:[.,]\d{2})?(?=[\s.]*$)"
    r"|(?<!\S)\d{2,3} \d{3}(?=\s*$)"
    r"|(?<!\S)0(?:[.,]00)?(?!\S)"
)
ANGKA_KECIL = re.compile(r"(?<!\S)[-(]?\d{1,3}(?:[.,]00)?\s?[-)]?$")
AWAL_QTY = re.compile(r"^(\d{1,3}(?:[.,]\d{1,3})?)\s*[xX×]?(?=\s|$)")
AKHIR_QTY = re.compile(r"\s[xX×]?(\d{1,3})\s*[xX×]?$")

REKAP = {"food", "beverage", "beverages", "others", "before rounding"}

KATA_KUNCI = [
    ("pembulatan", ["rounding", "rounded", "pembulatan", "round"]),
    ("subtotal", ["subtotal", "sub total", "subttl", "harga jual", "net sales"]),
    ("diskon", ["discount", "diskon", "disc", "potongan", "saving"]),
    ("layanan", ["service", "service charge", "svc chg", "serv charge", "svc", "sc"]),
    ("kembali", ["change", "kembali", "kembalian", "changed", "cg"]),
    ("jumlah_item", ["total item", "total items", "total qty", "jumlah item", "items"]),
    ("pajak", ["tax", "pb", "pb1", "pbi", "pajak", "ppn", "vat", "p rest", "pjr", "tx1", "restaurant tax"]),
    (
        "total_akhir",
        [
            "grand total",
            "grandtotal",
            "netto",
            "net total",
            "total bayar",
            "amount due",
            "balance due",
            "due",
        ],
    ),
    ("total", ["total", "tl", "jumlah"]),
    ("tunai", ["cash", "cashidr", "tunai", "bayar"]),
    (
        "bayar",
        [
            "card",
            "debit",
            "credit",
            "kredit",
            "visa",
            "bca",
            "edc",
            "ovo",
            "gopay",
            "voucher",
            "payment",
            "flazz",
        ],
    ),
]


def _rapikan(teks):
    teks = teks.lower().replace("!", "l").replace("|", "l")
    teks = re.sub(r"\b(tax|vat|ppn|disc)(\d)", r"\1 \2", teks)
    teks = re.sub(r"(?<=[a-z])0|0(?=[a-z])", "o", teks)
    return re.sub(r"[^a-z0-9]+", " ", teks).strip()


def _cocok(kata, kunci):
    if len(kunci.replace(" ", "")) <= 4:
        return len(kata) <= 3 and f" {kunci} " in f" {' '.join(kata)} "
    lebar = len(kunci.split())
    potongan = [" ".join(kata[i : i + lebar]) for i in range(max(1, len(kata) - lebar + 1))]
    return any(fuzz.ratio(kunci, p) >= 80 for p in potongan)


def kategori(teks):
    kata = [k for k in _rapikan(UANG.sub(" ", teks)).split() if not k.isdigit()]
    if not kata:
        return None
    if " ".join(kata) in REKAP:
        return "rekap"
    for nama, daftar in KATA_KUNCI:
        if any(_cocok(kata, k) for k in daftar):
            return nama
    return None


def _selisih_tinggi(a, b):
    kiri, kanan = (a, b) if a.kiri < b.kiri else (b, a)
    bobot_a, bobot_b = (a.kanan - a.kiri) ** 2, (b.kanan - b.kiri) ** 2
    miring = (a.miring * bobot_a + b.miring * bobot_b) / max(bobot_a + bobot_b, 1)
    jarak = (kanan.kiri + kanan.kanan - kiri.kiri - kiri.kanan) / 2
    return abs(kiri.tengah + miring * jarak - kanan.tengah)


def susun_baris(kata):
    baris = []
    for k in sorted(kata, key=lambda k: k.tengah):
        terbaik = None
        for b in baris:
            dekat = min(b, key=lambda t: max(t.kiri - k.kanan, k.kiri - t.kanan))
            tumpang = min(dekat.kanan, k.kanan) - max(dekat.kiri, k.kiri)
            jarak = _selisih_tinggi(dekat, k)
            batas = 0.55 * min(max(dekat.tinggi, k.tinggi), 1.5 * min(dekat.tinggi, k.tinggi))
            if jarak < batas and tumpang < 0.3 * min(dekat.kanan - dekat.kiri, k.kanan - k.kiri):
                if terbaik is None or jarak < terbaik[0]:
                    terbaik = (jarak, b)
        if terbaik:
            terbaik[1].append(k)
        else:
            baris.append([k])
    baris.sort(key=lambda b: min(b, key=lambda k: k.kiri).tengah)
    return [" ".join(k.teks for k in sorted(b, key=lambda k: k.kiri)) for b in baris]


def _nominal(baris):
    baris = re.sub(r"([.,])[.,]+", r"\1", baris)
    baris = re.sub(r"(?<=\d)[oO](?=[\d.,])|(?<=[\d.,])[oO](?=\d|\b)", "0", baris)
    temuan = [(m.start(), ke_rupiah(m.group())) for m in UANG.finditer(baris)]
    return baris, temuan


def _nama(teks):
    teks = re.sub(r"^\W*(?:\d{1,3}\s*[xX×]?|\d{4,8})\s+(?=\D)", "", teks)
    teks = re.sub(r"\b[Rr][Pp]\.?|[@·]", " ", teks)
    teks = re.sub(r"\s+\d{1,3}\s*[xX×]?\s*$|\s+[xX×]\s*\d*\s*$", "", teks)
    return re.sub(r"\s+", " ", teks).strip(" .:-~*=")


def _punya_huruf(teks):
    return len(re.findall(r"[^\W\d_]", teks)) >= 2


def _qty(teks):
    cocok = AWAL_QTY.search(teks.strip()) or AKHIR_QTY.search(teks.rstrip(" @"))
    return float(cocok.group(1).replace(",", ".")) if cocok else None


def urai(baris):
    item = []
    ringkasan = []
    nama_tertunda = None
    qty_tertunda = None
    menunggu = None
    menunggu_diskon = False
    masih_item = True

    for teks in baris:
        teks, temuan = _nominal(teks)
        jenis = kategori(teks)
        nilai = temuan[-1][1] if temuan else None

        if jenis == "rekap":
            continue
        if jenis in ("jumlah_item", "layanan", "bayar") and item:
            masih_item = False
        if jenis == "kembali" and masih_item and nilai is not None:
            jenis = None

        if masih_item and jenis in (None, "diskon", "layanan", "jumlah_item", "bayar"):
            kiri = teks[: temuan[0][0]] if temuan else teks
            nama = _nama(kiri)
            baris_diskon = menunggu_diskon and fuzz.ratio(_rapikan(nama), "amount") >= 80
            menunggu_diskon = False
            if item and (jenis == "diskon" or baris_diskon or (nilai is not None and nilai < 0)):
                if nilai is None:
                    menunggu_diskon = True
                else:
                    item[-1].diskon += abs(nilai)
                continue
            if nilai is None:
                if _punya_huruf(nama):
                    nama_tertunda, qty_tertunda = nama, _qty(kiri)
                continue
            if not _punya_huruf(nama):
                if nilai and QTY_KALI_SATUAN.fullmatch(teks):
                    qty_tertunda = _qty(kiri)
                    continue
                if not nama_tertunda:
                    continue
                nama = nama_tertunda
            item.append(Item(nama=nama, qty=_qty(kiri) or qty_tertunda, harga=nilai))
            nama_tertunda = qty_tertunda = None
            continue

        masih_item = False
        if nilai is None and jenis in ("kembali", "pembulatan", "diskon", "pajak"):
            kecil = ANGKA_KECIL.search(teks)
            if kecil and (jenis != "pajak" or len(kecil.group()) == 3):
                nilai = ke_rupiah(kecil.group())
        if jenis is None:
            if nilai is not None:
                ringkasan.append((menunggu or "tanpa_nama", nilai))
                menunggu = None
        elif nilai is None:
            menunggu = jenis
        else:
            if menunggu == "total_akhir" and jenis == "tunai" and len(temuan) == 2:
                ringkasan.append(("total_akhir", nilai))
            ringkasan.append((jenis, nilai))
            menunggu = None

    return _rangkum(item, ringkasan)


def _rangkum(item, ringkasan):
    def semua(nama):
        return [n for j, n in ringkasan if j == nama]

    subtotal = [n for n in semua("subtotal") if n][:1]
    akhir = semua("total_akhir")
    biasa = semua("total")
    if not akhir and len(biasa) >= 2:
        akhir = biasa[-1:]
    if not akhir:
        akhir = _total_tanpa_nama(ringkasan, bool(subtotal))
    if not akhir:
        akhir, biasa = biasa, []
    if not akhir and semua("pajak"):
        akhir = semua("subtotal")[1:]
    if not akhir:
        akhir = semua("bayar")[:1]
    if not subtotal:
        subtotal = biasa[:1] or [n for n in semua("jumlah_item") if n >= 1000][:1]

    return Struk(
        item=item,
        subtotal=subtotal[0] if subtotal else None,
        diskon=sum(abs(n) for n in semua("diskon")),
        layanan=sum(semua("layanan")),
        pajak=sum(semua("pajak")),
        pembulatan=sum(semua("pembulatan")),
        total=akhir[-1] if akhir else None,
    )


def _total_tanpa_nama(ringkasan, ada_subtotal):
    jenis = [j for j, _ in ringkasan]
    if "total" in jenis and (ada_subtotal or "pajak" not in jenis[jenis.index("total") :]):
        return []
    calon = []
    for j, nilai in ringkasan:
        if j in ("tunai", "bayar", "kembali"):
            break
        if j in ("subtotal", "pajak", "layanan", "total"):
            calon = []
        elif j == "tanpa_nama":
            calon.append(nilai)
    return calon[:1]


def baca(kata):
    return urai(susun_baris(kata))
