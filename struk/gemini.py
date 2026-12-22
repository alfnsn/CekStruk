import os
import time

import cv2
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError

from struk.model import Item, Struk
from struk.ocr import CACHE, buka_gambar
from struk.rupiah import ke_rupiah

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
JEDA = float(os.getenv("GEMINI_JEDA", "13"))

PERINTAH = """Baca struk belanja Indonesia pada foto ini.

Salin angka persis seperti tercetak, termasuk titik atau komanya. Jangan menghitung,
membetulkan, atau menebak angka. Kalau suatu bagian tidak ada atau tidak terbaca, isi null.

- item: satu entri per barang yang dibeli. harga adalah total baris (paling kanan),
  bukan harga satuan. Tambahan menu yang punya harga sendiri ditulis sebagai item terpisah.
  Baris rekap seperti FOOD atau BEVERAGES bukan item.
- diskon pada item hanya untuk potongan yang tercetak tepat di bawah barang itu.
- subtotal, layanan, pajak, pembulatan, dan total diambil dari bagian ringkasan.
- total adalah jumlah akhir yang harus dibayar, bukan uang yang diserahkan pembeli."""


class ItemTercetak(BaseModel):
    nama: str
    qty: str | None = None
    harga: str
    diskon: str | None = None


class StrukTercetak(BaseModel):
    item: list[ItemTercetak]
    subtotal: str | None = None
    diskon: str | None = None
    layanan: str | None = None
    pajak: str | None = None
    pembulatan: str | None = None
    total: str | None = Field(default=None, description="Jumlah akhir yang harus dibayar")


class KuotaHabis(Exception):
    pass


class GeminiSibuk(KuotaHabis):
    pass


def _qty(teks):
    try:
        return float((teks or "").lower().strip(" x@").replace(",", "."))
    except ValueError:
        return None


def ke_struk(cetak):
    item = []
    for i in cetak.item:
        harga = ke_rupiah(i.harga)
        if harga is not None:
            diskon = abs(ke_rupiah(i.diskon) or 0)
            item.append(Item(nama=i.nama, qty=_qty(i.qty), harga=harga, diskon=diskon))
    return Struk(
        item=item,
        subtotal=ke_rupiah(cetak.subtotal),
        diskon=abs(ke_rupiah(cetak.diskon) or 0),
        layanan=ke_rupiah(cetak.layanan) or 0,
        pajak=ke_rupiah(cetak.pajak) or 0,
        pembulatan=ke_rupiah(cetak.pembulatan) or 0,
        total=ke_rupiah(cetak.total),
    )


def minta(gambar, klien=None):
    import httpx2
    from google import genai
    from google.genai import errors, types

    klien = klien or genai.Client(
        http_options=types.HttpOptions(
            timeout=60_000,
            retry_options=types.HttpRetryOptions(attempts=3, initial_delay=15, max_delay=60),
        )
    )
    jpeg = cv2.imencode(".jpg", gambar, [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tobytes()
    try:
        respons = klien.models.generate_content(
            model=MODEL,
            contents=[types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"), PERINTAH],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=StrukTercetak.model_json_schema(),
            ),
        )
    except errors.ClientError as e:
        if e.code == 429:
            raise KuotaHabis("Kuota Gemini habis. Hasil yang sudah ada tersimpan, lanjutkan nanti.") from e
        raise
    except (errors.ServerError, httpx2.TransportError) as e:
        raise GeminiSibuk(
            f"{MODEL} tidak menjawab. Hasil yang sudah ada tersimpan. "
            "Coba lagi nanti atau ganti GEMINI_MODEL di .env."
        ) from e
    return respons.text or ""


def baca_gambar(gambar):
    try:
        return ke_struk(StrukTercetak.model_validate_json(minta(gambar)))
    except ValidationError:
        return Struk()


def baca_berkas(path):
    simpanan = CACHE / MODEL / path.parent.name / f"{path.stem}.json"
    if not simpanan.exists():
        teks = minta(buka_gambar(path))
        simpanan.parent.mkdir(parents=True, exist_ok=True)
        simpanan.write_text(teks, encoding="utf-8")
        time.sleep(JEDA)
    try:
        return ke_struk(StrukTercetak.model_validate_json(simpanan.read_text(encoding="utf-8")))
    except ValidationError:
        return Struk()
