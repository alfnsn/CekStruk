import argparse
import csv
import json
import os
from pathlib import Path

from struk import aturan, gemini
from struk.data import muat
from struk.kembar import kembaran
from struk.metrik import nilai_satu, rangkum
from struk.ocr import baca_kata
from struk.periksa import periksa

HASIL = Path("hasil")
README = Path("README.md")
PENGANTAR = {
    "validasi-20": "20 struk validasi pertama:",
    "uji": "100 struk uji, dijalankan sekali setelah semua pengaturan selesai:",
}
SETELAN = Path(__file__).parent / "setelan.json"
NAMA = {
    "tesseract": "Tesseract + aturan",
    "rapidocr": "RapidOCR + aturan",
    "gemini": f"Gemini ({gemini.MODEL})",
}


def baca(metode, path):
    if metode == "gemini":
        return gemini.baca_berkas(path)
    return aturan.baca(baca_kata(path, metode))


def jalankan(metode, split, n):
    baris, versi_label = [], set()
    dilewati = kembaran(json.loads(SETELAN.read_text())) if split == "latih" else set()
    for nomor, gambar, label, versi in muat(split, n):
        if nomor in dilewati or label.total is None or not label.item:
            continue
        versi_label.add(versi)
        tebakan = baca(metode, gambar)
        nilai = nilai_satu(tebakan, label)
        baris.append(
            {
                "nomor": nomor,
                "total_label": label.total,
                "total_tebakan": tebakan.total,
                **nilai,
                "label_janggal": periksa(label)["perlu_review"],
            }
        )
        print(f"\r{metode} {split} {len(baris)}", end="", flush=True)
    print()
    ringkasan = {
        "metode": metode,
        "nama": NAMA[metode],
        "split": split,
        "versi_label": sorted(versi_label),
        **rangkum(baris),
    }
    return baris, ringkasan


def simpan(folder, metode, baris, ringkasan):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{metode}.csv", "w", newline="", encoding="utf-8") as f:
        tulis = csv.DictWriter(f, fieldnames=list(baris[0]))
        tulis.writeheader()
        tulis.writerows({**b, "masalah": "; ".join(b["masalah"])} for b in baris)
    (folder / f"{metode}.json").write_text(json.dumps(ringkasan, indent=2), encoding="utf-8")


def _persen(nilai):
    return f"{nilai * 100:.1f}%".replace(".", ",")


def tabel(folder):
    baris = [
        "| Metode | Struk | Total benar | Item precision | Item recall | Salah baca yang ditandai | Lolos | Alarm palsu |",
        "|---|---|---|---|---|---|---|---|",
    ]
    versi = set()
    for metode, nama in NAMA.items():
        berkas = folder / f"{metode}.json"
        if not berkas.exists():
            continue
        r = json.loads(berkas.read_text(encoding="utf-8"))
        versi.update(r["versi_label"])
        baris.append(
            f"| {r.get('nama', nama)} | {r['jumlah_struk']} | {_persen(r['total_benar'])} "
            f"| {_persen(r['item_precision'])} | {_persen(r['item_recall'])} "
            f"| {r['salah_baca_ditandai']} dari {r['salah_baca']} "
            f"| {r['salah_baca'] - r['salah_baca_ditandai']} "
            f"| {r['benar_ditandai']} dari {r['benar']} |"
        )
    if not versi:
        return ""
    baris += ["", f"Label CORD versi {', '.join(sorted(versi))}."]
    return "\n".join(baris)


def perbarui_readme(penanda, isi):
    if not README.exists():
        return
    teks = README.read_text(encoding="utf-8")
    awal, akhir = f"<!-- {penanda} -->", f"<!-- /{penanda} -->"
    if awal in teks and akhir in teks:
        depan, sisa = teks.split(awal, 1)
        belakang = sisa.split(akhir, 1)[1]
        README.write_text(f"{depan}{awal}\n{isi}\n{akhir}{belakang}", encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--metode", nargs="+", choices=list(NAMA), default=["tesseract", "rapidocr"])
    p.add_argument("--split", choices=["latih", "validasi", "uji"], default="validasi")
    p.add_argument("--n", type=int)
    a = p.parse_args()

    if a.split == "uji" and a.n:
        raise SystemExit("Data uji dipakai utuh, sekali saja. Jangan pakai --n.")
    if "gemini" in a.metode and not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Isi GEMINI_API_KEY di berkas .env dulu.")
    folder = HASIL / (f"{a.split}-{a.n}" if a.n else a.split)
    for metode in a.metode:
        if a.split == "uji" and (folder / f"{metode}.json").exists():
            print(f"{metode} sudah pernah diuji, hasil lama dipakai")
            continue
        try:
            simpan(folder, metode, *jalankan(metode, a.split, a.n))
        except gemini.KuotaHabis as e:
            print(f"\n{e}")
    isi = tabel(folder)
    if isi:
        perbarui_readme(folder.name, "\n\n".join(filter(None, [PENGANTAR.get(folder.name), isi])))
        print(isi)
