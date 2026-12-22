import argparse
import io
import json
import urllib.request
import zipfile
from pathlib import Path

from struk.label import ke_struk

AKAR = Path("data/cord")
REPO_HF = "naver-clova-ix/cord-v2"
SPLIT_HF = {"latih": "train", "validasi": "validation", "uji": "test"}
RILIS_DOCTR = "https://github.com/mindee/doctr/releases/download/v0.1.1/"
SPLIT_DOCTR = {"latih": "cord_train.zip", "validasi": "cord_test.zip"}


def _simpan(split, nomor, gambar, label):
    folder = AKAR / split
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{nomor:05d}.png").write_bytes(gambar)
    ringkas = {"meta": label["meta"], "valid_line": label["valid_line"]}
    (folder / f"{nomor:05d}.json").write_text(json.dumps(ringkas), encoding="utf-8")


def unduh_hf(split):
    import pyarrow.parquet as pq
    from huggingface_hub import snapshot_download

    pola = f"data/{SPLIT_HF[split]}-*.parquet"
    folder = Path(snapshot_download(REPO_HF, repo_type="dataset", allow_patterns=pola))
    jumlah = 0
    for berkas in sorted(folder.glob(pola)):
        for potong in pq.ParquetFile(berkas).iter_batches(batch_size=20):
            for baris in potong.to_pylist():
                label = json.loads(baris["ground_truth"])
                _simpan(split, label["meta"]["image_id"], baris["image"]["bytes"], label)
                jumlah += 1
    return jumlah


def unduh_doctr(split):
    if split not in SPLIT_DOCTR:
        raise SystemExit("Salinan docTR tidak punya split uji. Pakai --sumber hf.")
    with urllib.request.urlopen(RILIS_DOCTR + SPLIT_DOCTR[split]) as respons:
        arsip = zipfile.ZipFile(io.BytesIO(respons.read()))
    daftar = sorted(n for n in arsip.namelist() if n.endswith(".json"))
    for nama in daftar:
        label = json.loads(arsip.read(nama))
        gambar = arsip.read(nama.replace("json/", "image/").replace(".json", ".png"))
        _simpan(split, label["meta"]["image_id"], gambar, label)
    return len(daftar)


def muat(split, n=None):
    berkas = sorted((AKAR / split).glob("*.json"))
    if not berkas:
        raise SystemExit(f"Data {split} belum ada. Jalankan: python -m struk.data --split {split}")
    for b in berkas[:n]:
        label = json.loads(b.read_text(encoding="utf-8"))
        yield b.stem, b.with_suffix(".png"), ke_struk(label), label["meta"].get("version", "")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", nargs="+", choices=list(SPLIT_HF), default=["validasi", "uji"])
    p.add_argument("--sumber", choices=["hf", "doctr"], default="hf")
    a = p.parse_args()
    unduh = unduh_hf if a.sumber == "hf" else unduh_doctr
    for split in a.split:
        print(split, unduh(split), "struk")
