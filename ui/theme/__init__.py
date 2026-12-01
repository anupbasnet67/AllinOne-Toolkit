"""Theme loader: fills style.qss with tokens and applies font, palette and stylesheet."""

import re
from pathlib import Path

from PySide6.QtGui import QColor, QFont, QPalette

from .tokens import BASE_POINT_SIZE, FONT_FAMILIES, LIGHT

_TEMPLATE = Path(__file__).with_name("style.qss")
_current = dict(LIGHT)


def token(name):
    return _current[name]


def color(name):
    """QColor for a token (hex string or (r, g, b, a) tuple)."""
    value = _current[name]
    return QColor(*value) if isinstance(value, tuple) else QColor(value)


def app_font(point_size=BASE_POINT_SIZE):
    font = QFont()
    font.setFamilies(FONT_FAMILIES)
    font.setPointSizeF(point_size)
    return font


def build_stylesheet(tokens):
    template = _TEMPLATE.read_text(encoding="utf-8")

    def substitute(match):
        value = tokens[match.group(1)]
        if not isinstance(value, str):
            raise ValueError(f"Token {match.group(1)!r} is painter-only and can't be used in QSS")
        return value

    return re.sub(r"\{\{([\w.]+)\}\}", substitute, template)


def apply_theme(app, tokens=LIGHT):
    _current.clear()
    _current.update(tokens)

    # Fusion respects QSS fully; the native Windows style ignores parts of it.
    app.setStyle("Fusion")
    app.setFont(app_font())

    palette = QPalette()
    roles = {
        QPalette.ColorRole.Window: "bg.canvas",
        QPalette.ColorRole.WindowText: "text.primary",
        QPalette.ColorRole.Base: "bg.surface",
        QPalette.ColorRole.AlternateBase: "bg.sunken",
        QPalette.ColorRole.Text: "text.primary",
        QPalette.ColorRole.Button: "bg.surface",
        QPalette.ColorRole.ButtonText: "text.primary",
        QPalette.ColorRole.Highlight: "accent",
        QPalette.ColorRole.HighlightedText: "text.onAccent",
        QPalette.ColorRole.ToolTipBase: "text.primary",
        QPalette.ColorRole.ToolTipText: "bg.surface",
        QPalette.ColorRole.PlaceholderText: "text.muted",
        QPalette.ColorRole.Link: "accent",
    }
    for role, name in roles.items():
        palette.setColor(role, color(name))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, color("text.muted"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, color("text.muted"))
    app.setPalette(palette)

    app.setStyleSheet(build_stylesheet(_current))


def repolish(widget, recursive=False):
    """Re-apply QSS after changing a dynamic property."""
    from PySide6.QtWidgets import QWidget

    for w in [widget] + (widget.findChildren(QWidget) if recursive else []):
        w.style().unpolish(w)
        w.style().polish(w)
        w.update()
