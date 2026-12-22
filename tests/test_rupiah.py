import pytest

from struk.rupiah import format_rupiah, ke_rupiah


@pytest.mark.parametrize(
    "teks, hasil",
    [
        ("15.000", 15000),
        ("15,000", 15000),
        ("Rp 15.000", 15000),
        ("@22,000", 22000),
        ("1.250.000", 1250000),
        ("15,000.00", 15000),
        ("9.500,00", 9500),
        ("14, 000", 14000),
        ("·43,182", 43182),
        ("-2,300", -2300),
        ("5,471-", -5471),
        ("(2,300)", -2300),
        ("20000", 20000),
        ("0", 0),
        ("20.000%", None),
        ("-20.000%", None),
        ("10% 4,818", 4818),
        ("-", None),
        ("", None),
        (None, None),
    ],
)
def test_ke_rupiah(teks, hasil):
    assert ke_rupiah(teks) == hasil


def test_format_rupiah():
    assert format_rupiah(1250000) == "Rp1.250.000"
    assert format_rupiah(-45) == "-Rp45"
    assert format_rupiah(None) == "-"
