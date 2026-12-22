from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from struk import ocr
from struk.ocr import Kata

APP = Path(__file__).parent.parent / "app.py"


def kata(*baris):
    hasil = []
    for i, (kiri, kanan) in enumerate(baris):
        hasil.append(Kata(kiri, 10, 100, 40 * i, 20, 1))
        hasil.append(Kata(kanan, 300, 380, 40 * i, 20, 1))
    return hasil


@pytest.fixture
def app(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setitem(
        ocr.MESIN,
        "rapidocr",
        lambda gambar: kata(("KOPI SUSU", "18.000"), ("ROTI", "10.000"), ("TOTAL", "23.000")),
    )
    at = AppTest.from_file(APP, default_timeout=30).run()
    tombol(at, "Pakai struk contoh").click().run()
    assert not at.exception
    return at


def tombol(at, teks):
    return next(b for b in at.button if b.label == teks)


def disetujui(at):
    return [a for a in at.session_state["arsip"].values() if a["disetujui_pada"]]


def isian(at, awalan):
    return next(n for n in at.number_input if n.key.startswith(awalan))


def pilih(at, urutan):
    kotak = next(s for s in at.selectbox if s.label == "Struk")
    kotak.set_value(list(at.session_state["arsip"])[urutan]).run()


def test_struk_janggal_tidak_bisa_langsung_disetujui(app):
    assert "Rp28.000 tidak sama dengan total Rp23.000" in app.error[0].value
    assert tombol(app, "Setujui").disabled
    assert disetujui(app) == []


def test_koreksi_lalu_setujui(app):
    isian(app, "total-").set_value(28000).run()
    assert not app.error
    tombol(app, "Setujui").click().run()
    assert [a["struk"].total for a in disetujui(app)] == [28000]


def test_ubah_angka_membatalkan_persetujuan(app):
    app.checkbox[0].check().run()
    tombol(app, "Setujui").click().run()
    assert len(disetujui(app)) == 1
    isian(app, "pajak-").set_value(500).run()
    assert disetujui(app) == []


def test_koreksi_tidak_hilang_saat_pindah_struk(app):
    isian(app, "total-").set_value(28000).run()
    pilih(app, 1)
    pilih(app, 0)
    assert isian(app, "total-").value == 28000


def test_koreksi_tidak_memindahkan_pilihan(app):
    pilih(app, 2)
    isian(app, "total-").set_value(28000).run()
    tombol(app, "Setujui").click().run()
    assert [a["berkas"] for a in disetujui(app)] == ["struk-3.jpg"]
