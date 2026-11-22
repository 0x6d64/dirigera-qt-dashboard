"""Render assets/icon.svg into assets/icon.png (256 px) and assets/icon.ico.

The SVG is the source; run this again after editing it (from the repo root):

    uv run python tools/make_icon.py

The .ico holds PNG images at the sizes Windows asks for.
"""

import struct
import sys
from pathlib import Path

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PyQt6.QtGui import QGuiApplication, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def render(renderer: QSvgRenderer, size: int) -> QImage:
    """Return the SVG drawn on a transparent square of `size` pixels."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    return image


def png_bytes(image: QImage) -> bytes:
    """Return `image` encoded as PNG."""
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    buffer.close()
    return bytes(data.data())


def ico_bytes(images: dict[int, bytes]) -> bytes:
    """Pack PNG images (by pixel size) into one .ico file."""
    header = struct.pack("<HHH", 0, 1, len(images))
    entries = b""
    body = b""
    offset = 6 + 16 * len(images)
    for size, data in images.items():
        entries += struct.pack(
            "<BBBBHHII",
            size % 256,  # 256 is stored as 0
            size % 256,
            0,
            0,
            1,
            32,
            len(data),
            offset + len(body),
        )
        body += data
    return header + entries + body


def main() -> int:
    _app = QGuiApplication(sys.argv)
    renderer = QSvgRenderer(str(ASSETS / "icon.svg"))
    if not renderer.isValid():
        print("assets/icon.svg could not be read.")
        return 1
    images = {size: png_bytes(render(renderer, size)) for size in ICO_SIZES}
    (ASSETS / "icon.png").write_bytes(images[256])
    (ASSETS / "icon.ico").write_bytes(ico_bytes(images))
    print(f"wrote icon.png and icon.ico ({len(images)} sizes) to {ASSETS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
