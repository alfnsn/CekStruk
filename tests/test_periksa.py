from struk.periksa import periksa_struk


def item(*harga):
    return [{"harga": h} for h in harga]


def lolos(*args, **kwargs):
    return not periksa_struk(*args, **kwargs)["perlu_review"]


def test_struk_biasa():
    assert lolos(item(12727, 10000), 22727, 2273, 25000)


def test_total_salah_baca():
    hasil = periksa_struk(item(12727, 10000), 22727, 2273, 26000)
    assert hasil["perlu_review"]
    assert hasil["masalah"] == ["subtotal + pajak 25000 tidak sama dengan total 26000"]
    assert hasil["bagian"] == ["pajak", "subtotal", "total"]


def test_item_terlewat():
    hasil = periksa_struk(item(12727), 22727, 2273, 25000)
    assert hasil["masalah"] == ["jumlah item 12727 tidak sama dengan subtotal 22727"]


def test_tanpa_subtotal():
    assert lolos(item(15000, 20000), None, 0, 35000)
    assert not lolos(item(15000), None, 0, 35000)


def test_diskon_per_item():
    barang = [{"harga": 11500, "diskon": 2300}, {"harga": 11000, "diskon": 2200}]
    assert lolos(barang, 18000, 0, 18000)


def test_diskon_layanan_pembulatan():
    assert lolos(item(100000), 100000, 9450, 104000, diskon=10000, layanan=4500, pembulatan=50)


def test_subtotal_sesudah_diskon():
    assert lolos(item(100000), 90000, 9000, 99000, diskon=10000)


def test_harga_sudah_termasuk_pajak():
    assert lolos(item(44000, 25000), 62727, 6272, 69000)


def test_tidak_terbaca():
    hasil = periksa_struk([], None, 0, None)
    assert hasil["masalah"] == ["item tidak terbaca", "total tidak terbaca"]
