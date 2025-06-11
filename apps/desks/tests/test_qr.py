from apps.desks.qr import make_qr_svg


def test_make_qr_svg_returns_svg_document():
    svg = make_qr_svg("https://example.com/desks/scan/abc/")

    assert svg.startswith("<svg") or svg.startswith("<?xml")
    assert "</svg>" in svg


def test_different_data_gives_different_codes():
    assert make_qr_svg("first") != make_qr_svg("second")
