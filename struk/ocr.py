import json
import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

CACHE = Path("data/cache")


@dataclass
class Kata:
    teks: str
    kiri: float
    kanan: float
    tengah: float
    tinggi: float
    skor: float
    miring: float = 0.0


def buka_gambar(sumber, sisi_maks=2000):
    if isinstance(sumber, (str, Path)):
        sumber = Path(sumber).read_bytes()
    gambar = cv2.imdecode(np.frombuffer(sumber, np.uint8), cv2.IMREAD_COLOR)
    if gambar is None:
        raise ValueError("Berkas bukan gambar yang bisa dibaca")
    skala = sisi_maks / max(gambar.shape[:2])
    if skala < 1:
        gambar = cv2.resize(gambar, None, fx=skala, fy=skala, interpolation=cv2.INTER_AREA)
    return gambar


def _luruskan(kotak):
    sudut = [(math.atan2(k[1][1] - k[0][1], k[1][0] - k[0][0]), math.dist(k[0], k[1])) for k in kotak]
    sudut.sort()
    setengah = sum(b for _, b in sudut) / 2
    jalan = 0
    miring = 0
    for s, bobot in sudut:
        jalan += bobot
        if jalan >= setengah:
            miring = s
            break
    c, s = math.cos(-miring), math.sin(-miring)
    putar = np.array([[c, -s], [s, c]])
    return [np.asarray(k, float) @ putar.T for k in kotak]


@lru_cache(maxsize=1)
def _mesin_rapid():
    from rapidocr import RapidOCR

    return RapidOCR(params={"Global.log_level": "error", "Global.use_cls": False})


def ocr_rapid(gambar):
    hasil = _mesin_rapid()(gambar)
    if hasil.boxes is None:
        return []
    kata = []
    for k, teks, skor in zip(_luruskan(hasil.boxes), hasil.txts, hasil.scores):
        kiri, kanan = min(k[0][0], k[3][0]), max(k[1][0], k[2][0])
        tinggi = (math.dist(k[0], k[3]) + math.dist(k[1], k[2])) / 2
        atas, bawah = k[1] - k[0], k[2] - k[3]
        miring = (atas[1] + bawah[1]) / max(atas[0] + bawah[0], 1)
        kata.append(Kata(teks, kiri, kanan, k[:, 1].mean(), tinggi, float(skor), miring))
    return kata


def _siapkan_untuk_tesseract(gambar):
    abu = cv2.cvtColor(gambar, cv2.COLOR_BGR2GRAY)
    lebar = abu.shape[1]
    if lebar < 1200:
        abu = cv2.resize(abu, None, fx=1200 / lebar, fy=1200 / lebar, interpolation=cv2.INTER_CUBIC)
    latar = cv2.medianBlur(cv2.dilate(abu, np.ones((15, 15), np.uint8)), 31)
    rata = 255 - cv2.absdiff(abu, latar)
    rata = cv2.normalize(rata, None, 0, 255, cv2.NORM_MINMAX)
    return cv2.threshold(rata, 0, 255, cv2.THRESH_OTSU)[1]


def ocr_tesseract(gambar):
    import pytesseract

    data = pytesseract.image_to_data(
        _siapkan_untuk_tesseract(gambar),
        lang="eng",
        config="--psm 11",
        output_type=pytesseract.Output.DICT,
    )
    kata = []
    for i, teks in enumerate(data["text"]):
        if not teks.strip() or float(data["conf"][i]) < 0:
            continue
        x, y, w, h = (data[k][i] for k in ("left", "top", "width", "height"))
        kata.append(Kata(teks, x, x + w, y + h / 2, h, float(data["conf"][i]) / 100))
    return kata


MESIN = {"tesseract": ocr_tesseract, "rapidocr": ocr_rapid}


def baca_kata(path, mesin):
    path = Path(path)
    simpanan = CACHE / mesin / path.parent.name / f"{path.stem}.json"
    if simpanan.exists():
        return [Kata(**k) for k in json.loads(simpanan.read_text(encoding="utf-8"))]
    kata = MESIN[mesin](buka_gambar(path))
    simpanan.parent.mkdir(parents=True, exist_ok=True)
    simpanan.write_text(json.dumps([asdict(k) for k in kata]), encoding="utf-8")
    return kata
