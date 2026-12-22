import os
import re
from datetime import datetime
from hashlib import sha1
from pathlib import Path

import pandas as pd
import streamlit as st

from struk import aturan, gemini
from struk.ekspor import csv_item, csv_struk
from struk.model import Item, Struk
from struk.ocr import MESIN, buka_gambar
from struk.periksa import periksa
from struk.rupiah import format_rupiah

NAMA_MESIN = {
    "rapidocr": "RapidOCR",
    "tesseract": "Tesseract",
    "gemini": "Gemini",
}
RINGKASAN = [
    ("subtotal", "Subtotal"),
    ("diskon", "Diskon"),
    ("layanan", "Layanan"),
    ("pajak", "Pajak"),
    ("pembulatan", "Pembulatan"),
    ("total", "Total"),
]
BOLEH_KOSONG = {"subtotal", "total"}

st.set_page_config(page_title="CekStruk", layout="wide")
st.html("<style>[data-testid='stElementToolbar'] {display: none}</style>")
arsip = st.session_state.setdefault("arsip", {})


def baca(isi, mesin):
    gambar = buka_gambar(isi)
    if mesin == "gemini":
        return gemini.baca_gambar(gambar)
    return aturan.baca(MESIN[mesin](gambar))


def tambah(nama, isi, mesin):
    kode = sha1(isi).hexdigest()[:12] + mesin
    if kode in arsip:
        return
    struk = baca(isi, mesin)
    arsip[kode] = {
        "berkas": nama,
        "foto": isi,
        "struk": struk,
        "disetujui_pada": None,
        **periksa(struk),
    }


def status(kode):
    a = arsip[kode]
    if a["disetujui_pada"]:
        return "disetujui"
    return "perlu diperiksa" if a["perlu_review"] else "hitungan cocok"


def ganti_struk():
    st.session_state.aktif = st.session_state.dipilih


def jelaskan(masalah):
    teks = re.sub(r"-?\d+", lambda m: format_rupiah(int(m.group())), masalah)
    return teks[0].upper() + teks[1:]


def angka(nilai):
    return 0 if nilai is None or pd.isna(nilai) else int(nilai)


def ke_item(tabel):
    hasil = []
    for baris in tabel.to_dict("records"):
        nama = baris["nama"] if isinstance(baris["nama"], str) else ""
        if not nama.strip() and pd.isna(baris["harga"]):
            continue
        qty = None if pd.isna(baris["qty"]) else float(baris["qty"])
        hasil.append(
            Item(nama=nama.strip(), qty=qty, harga=angka(baris["harga"]), diskon=angka(baris["diskon"]))
        )
    return hasil


with st.sidebar:
    st.header("CekStruk")
    pilihan = ["rapidocr", "tesseract"] + (["gemini"] if os.getenv("GEMINI_API_KEY") else [])
    mesin = st.selectbox("Pembaca", pilihan, format_func=NAMA_MESIN.get)
    if mesin == "gemini":
        st.warning(
            "Foto dikirim ke Google. Pada paket gratis, isinya bisa dipakai untuk pengembangan produk mereka."
        )
    else:
        st.caption("Foto diproses di aplikasi ini, tidak dikirim ke layanan lain.")
    unggahan = st.file_uploader("Foto struk", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    berkas = [(u.name, u.getvalue()) for u in unggahan]
    if st.button("Baca foto", type="primary", disabled=not berkas, width="stretch"):
        st.session_state.antrean = berkas
    contoh = sorted((Path(__file__).parent / "contoh").glob("*.jpg"))
    if contoh and st.button("Pakai struk contoh", width="stretch"):
        st.session_state.antrean = [(c.name, c.read_bytes()) for c in contoh]

for nama, isi in st.session_state.pop("antrean", []):
    try:
        with st.spinner(f"Membaca {nama}"):
            tambah(nama, isi, mesin)
    except gemini.KuotaHabis as e:
        st.error(str(e))
        break
    except Exception as e:
        st.error(f"{nama} gagal dibaca: {e}")

if not arsip:
    st.title("Ubah foto struk jadi data yang siap dicatat")
    st.write(
        "Unggah foto di panel kiri. Hasil bacaan diperiksa hitungannya, dan struk yang janggal "
        "ditandai supaya kamu cek dulu sebelum masuk ke CSV."
    )
    st.stop()

kiri, kanan = st.columns([5, 7], gap="large")

with kiri:
    daftar = list(arsip)
    st.session_state.dipilih = st.session_state.get("aktif", daftar[0])
    kode = st.selectbox(
        "Struk",
        daftar,
        format_func=lambda k: f"{arsip[k]['berkas']} ({status(k)})",
        key="dipilih",
        on_change=ganti_struk,
    )
    st.image(arsip[kode]["foto"], width="stretch")

data = arsip[kode]
if st.session_state.get("terbuka") != kode:
    st.session_state.terbuka = kode
    st.session_state.putaran = st.session_state.get("putaran", 0) + 1
    st.session_state.awal = data["struk"]
awal = st.session_state.awal
kunci = f"{kode}-{st.session_state.putaran}"

with kanan:
    tempat_status = st.container()
    judul_item = st.empty()
    tabel = st.data_editor(
        pd.DataFrame([i.model_dump() for i in awal.item], columns=["nama", "qty", "harga", "diskon"]).astype(
            {"nama": "object", "qty": "Float64", "harga": "Int64", "diskon": "Int64"}
        ),
        key=f"item-{kunci}",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "nama": st.column_config.TextColumn("Nama item", width=230),
            "qty": st.column_config.NumberColumn("Qty", min_value=0, width=60),
            "harga": st.column_config.NumberColumn("Harga baris", format="localized", step=1, width=100),
            "diskon": st.column_config.NumberColumn(
                "Diskon", format="localized", step=1, min_value=0, width=80
            ),
        },
    )

    nilai, label = {}, {}
    kolom = st.columns(2, gap="medium")
    for urutan, (nama, teks) in enumerate(RINGKASAN):
        with kolom[urutan // 3]:
            label[nama] = st.empty()
            isian = st.number_input(
                teks,
                value=getattr(awal, nama),
                step=1,
                key=f"{nama}-{kunci}",
                label_visibility="collapsed",
            )
            nilai[nama] = isian if nama in BOLEH_KOSONG else angka(isian)

    struk = Struk(item=ke_item(tabel), **nilai)
    if struk != data["struk"]:
        data["struk"] = struk
        data["disetujui_pada"] = None
        data.update(periksa(struk))
        st.rerun()

    def tandai(nama, teks):
        return f":red[**{teks}, periksa**]" if nama in data["bagian"] else teks

    judul_item.markdown(tandai("item", "Item"))
    for nama, teks in RINGKASAN:
        label[nama].markdown(f"{tandai(nama, teks)} &nbsp; {format_rupiah(nilai[nama])}")

    with tempat_status:
        if data["disetujui_pada"]:
            st.success(f"Disetujui {data['disetujui_pada']}")
        elif data["perlu_review"]:
            st.error("Perlu diperiksa  \n" + "  \n".join(jelaskan(m) for m in data["masalah"]))
        else:
            st.info("Hitungan cocok. Bandingkan sekilas dengan foto, lalu setujui.")

    if data["disetujui_pada"]:
        if st.button("Batalkan persetujuan"):
            data["disetujui_pada"] = None
            st.rerun()
    else:
        yakin = True
        if data["perlu_review"]:
            yakin = st.checkbox(
                "Angka sudah saya cocokkan dengan foto, hitungan di struknya memang begitu",
                key=f"yakin-{kunci}",
            )
        if st.button("Setujui", type="primary", disabled=not yakin or not struk.item or struk.total is None):
            data["disetujui_pada"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            st.rerun()

st.divider()
disetujui = [a for a in arsip.values() if a["disetujui_pada"]]
st.subheader("Ekspor")
st.write(f"{len(disetujui)} dari {len(arsip)} struk sudah disetujui. Hanya yang disetujui yang masuk ke CSV.")
pemisah = st.radio(
    "Pemisah kolom", [",", ";"], horizontal=True, format_func={",": "Koma", ";": "Titik koma"}.get
)
a, b, _ = st.columns([2, 2, 5])
a.download_button(
    "Unduh ringkasan struk",
    csv_struk(disetujui, pemisah),
    "struk.csv",
    "text/csv",
    disabled=not disetujui,
    width="stretch",
)
b.download_button(
    "Unduh rincian item",
    csv_item(disetujui, pemisah),
    "item.csv",
    "text/csv",
    disabled=not disetujui,
    width="stretch",
)
