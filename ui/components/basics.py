"""Small building blocks: typed labels, buttons, cards, formatting helpers."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QSizePolicy

from ui.assets import icon

ICON_COLORS = {
    "primary": ("text.onAccent", "text.onAccent"),
    "secondary": ("text.primary", "text.primary"),
    "ghost": ("text.secondary", "text.secondary"),
    "icon": ("text.secondary", "text.secondary"),
    "chip": ("text.secondary", "accent"),
    "danger": ("danger", "danger"),
}


def label(text="", role="body", word_wrap=False, parent=None):
    widget = QLabel(text, parent)
    widget.setProperty("role", role)
    widget.setWordWrap(word_wrap)
    return widget


def button(text="", variant="secondary", icon_name=None, tooltip=None, parent=None):
    """A QPushButton styled by variant (DESIGN.md §7.1). Focus ring shows for keyboard focus only."""
    widget = QPushButton(f" {text}" if text and icon_name else text, parent)
    widget.setProperty("variant", variant)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    if icon_name:
        normal, checked = ICON_COLORS.get(variant, ICON_COLORS["secondary"])
        widget.setIcon(icon(icon_name, normal, checked))
        widget.setIconSize(QSize(18, 18) if variant == "icon" else QSize(16, 16))
    if tooltip:
        widget.setToolTip(tooltip)
    return widget


def card(parent=None):
    frame = QFrame(parent)
    frame.setObjectName("Card")
    return frame


def expanding(widget):
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return widget


def format_bytes(size):
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} KB"
    return f"{size / (1024 * 1024):.1f} MB"
