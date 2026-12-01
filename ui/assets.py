"""Paths to bundled assets and tinted line icons (DESIGN.md §7.11)."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ui.theme import token

ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT / "icons&images"
ICONS_DIR = Path(__file__).resolve().parent / "icons"

IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.webp)"
SUPPORTED_LABEL = "PNG, JPG, JPEG, WebP"


def image_path(name):
    return str(IMAGES_DIR / name)


@lru_cache(maxsize=None)
def _svg_source(name):
    return (ICONS_DIR / f"{name}.svg").read_text(encoding="utf-8")


def _resolve(color):
    return token(color) if color and not color.startswith("#") else color


def icon_pixmap(name, color="text.secondary", size=20):
    """Render an SVG icon in a token (or hex) color, sharp on high-DPI screens."""
    screen = QGuiApplication.primaryScreen()
    ratio = max(2.0, screen.devicePixelRatio() if screen else 1.0)
    svg = _svg_source(name).replace("currentColor", _resolve(color))
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(round(size * ratio), round(size * ratio))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, pixmap.width(), pixmap.height()))
    painter.end()
    pixmap.setDevicePixelRatio(ratio)
    return pixmap


def icon(name, color="text.secondary", checked_color=None, size=20):
    """QIcon with optional checked-state color and a muted disabled state."""
    result = QIcon()
    result.addPixmap(icon_pixmap(name, color, size), QIcon.Mode.Normal, QIcon.State.Off)
    result.addPixmap(icon_pixmap(name, checked_color or color, size), QIcon.Mode.Normal, QIcon.State.On)
    result.addPixmap(icon_pixmap(name, "text.muted", size), QIcon.Mode.Disabled, QIcon.State.Off)
    return result
