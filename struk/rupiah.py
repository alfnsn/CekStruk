import re


def ke_rupiah(teks):
    if teks is None:
        return None
    if isinstance(teks, (int, float)):
        return int(teks)
    teks = re.sub(r"-?\s?[\d.,]+\s?%", "", str(teks)).replace(" ", "")
    cocok = re.search(r"\d[\d.,]*", teks)
    if not cocok:
        return None
    minus = bool(re.search(r"^[^\d]*-|-$|^\(", teks))
    angka = cocok.group().rstrip(".,")
    angka = re.sub(r"[.,]\d{1,2}$", "", angka)
    nilai = int(re.sub(r"\D", "", angka))
    return -nilai if minus else nilai


def format_rupiah(nilai):
    if nilai is None:
        return "-"
    tanda = "-" if nilai < 0 else ""
    return f"{tanda}Rp{abs(nilai):,}".replace(",", ".")
