"""Generowanie obrazów kodów QR naklejanych na stanowiskach."""

import qrcode
import qrcode.image.svg


def make_qr_svg(data):
    """Zwraca kod QR dla podanego tekstu jako dokument SVG (bez Pillow)."""
    image = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage)
    return image.to_string(encoding="unicode")
