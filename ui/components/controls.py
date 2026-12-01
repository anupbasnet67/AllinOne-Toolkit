"""Inspector panel, segmented control, status banner, toast, result stats, tool card."""

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout,
    QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from ui.assets import icon_pixmap
from ui.theme import color, repolish

from .basics import button, format_bytes, label


class InspectorSection(QFrame):
    def __init__(self, title, divider, parent=None):
        super().__init__(parent)
        self.setObjectName("InspectorSection")
        self.setProperty("divider", divider)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 16, 16, 16)
        self.body.setSpacing(10)
        self.body.addWidget(label(title, "section"))


class Inspector(QFrame):
    """Right-hand settings panel: scrolling sections + a pinned footer (DESIGN.md §6)."""

    WIDTH = 300

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setFixedWidth(self.WIDTH)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(1, 1, 1, 1)
        outer.setSpacing(0)

        self.scroll = scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setAutoFillBackground(False)
        body = QWidget()
        body.setAutoFillBackground(False)
        self._sections = QVBoxLayout(body)
        self._sections.setContentsMargins(0, 0, 0, 0)
        self._sections.setSpacing(0)
        self._sections.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        footer = QFrame()
        footer.setObjectName("InspectorFooter")
        self.footer = QVBoxLayout(footer)
        self.footer.setContentsMargins(16, 12, 16, 16)
        self.footer.setSpacing(12)
        self.banner = StatusBanner()
        self.footer.addWidget(self.banner)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        self.footer.addLayout(self.actions)
        outer.addWidget(footer)

    def reveal(self, widget):
        self.scroll.ensureWidgetVisible(widget, 0, 0)

    def add_section(self, title):
        section = InspectorSection(title, divider=self._sections.count() > 1)
        self._sections.insertWidget(self._sections.count() - 1, section)
        return section


class SegmentedControl(QFrame):
    """Exclusive options in one sunken track (DESIGN.md §7.3)."""

    changed = Signal(int)

    def __init__(self, options, columns=None, parent=None):
        super().__init__(parent)
        self.setObjectName("Segmented")
        grid = QGridLayout(self)
        grid.setContentsMargins(2, 2, 2, 2)
        grid.setSpacing(2)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        columns = columns or len(options)
        for index, text in enumerate(options):
            item = QPushButton(text.replace("&", "&&"))  # '&' would otherwise mark a mnemonic
            item.setCheckable(True)
            item.setCursor(Qt.CursorShape.PointingHandCursor)
            item.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            self.group.addButton(item, index)
            grid.addWidget(item, index // columns, index % columns)
        self.group.button(0).setChecked(True)
        self.group.idClicked.connect(self.changed)

    def current(self):
        return self.group.checkedId()

    def set_current(self, index):
        self.group.button(index).setChecked(True)


class StatusBanner(QFrame):
    """Inline tinted message: info / success / warning / danger (DESIGN.md §7.8)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Banner")
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(8)
        self.glyph = QLabel()
        self.glyph.setFixedSize(16, 16)
        row.addWidget(self.glyph, 0, Qt.AlignmentFlag.AlignTop)
        self.text = QLabel()
        self.text.setWordWrap(True)
        row.addWidget(self.text, 1)
        self.hide()

    def show_message(self, kind, text):
        self.setProperty("kind", kind)
        repolish(self, recursive=True)
        self.glyph.setPixmap(icon_pixmap(kind, kind, 16))
        self.text.setText(text)
        self.show()


class Toast(QFrame):
    """Floating notice in the top-right of its parent; hides itself after a few seconds."""

    TIMEOUT_MS = 3500

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setFixedWidth(340)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(color("shadow"))
        self.setGraphicsEffect(shadow)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 12, 8, 12)
        row.setSpacing(10)
        self.glyph = QLabel()
        self.glyph.setFixedSize(18, 18)
        row.addWidget(self.glyph, 0, Qt.AlignmentFlag.AlignTop)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.title = label("", "section")
        self.message = label("", "caption", word_wrap=True)
        texts.addWidget(self.title)
        texts.addWidget(self.message)
        row.addLayout(texts, 1)
        self.action = button("", "ghost")
        self.action.hide()
        row.addWidget(self.action, 0, Qt.AlignmentFlag.AlignVCenter)
        close = button("", "icon", "close", "Dismiss")
        close.setIconSize(QSize(14, 14))
        close.clicked.connect(self.hide)
        row.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self._callback = None
        self.action.clicked.connect(self._run_action)
        parent.installEventFilter(self)
        self.hide()

    def show_toast(self, kind, title, message="", action_text=None, action=None):
        self.setProperty("kind", kind)
        repolish(self)
        self.glyph.setPixmap(icon_pixmap(kind, kind, 18))
        self.title.setText(title)
        self.message.setText(message)
        self.message.setVisible(bool(message))
        self._callback = action
        self.action.setText(action_text or "")
        self.action.setVisible(bool(action_text))
        self.adjustSize()
        self._place()
        self.show()
        self.raise_()
        self._timer.start(self.TIMEOUT_MS)

    def _run_action(self):
        if self._callback:
            self._callback()
        self.hide()

    def _place(self):
        parent = self.parentWidget()
        self.move(parent.width() - self.width() - 24, 20)

    def eventFilter(self, obj, event):
        if obj is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            self._place()
        return False


class ResultStats(QFrame):
    """Before → After · Saved summary (DESIGN.md §7.9)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Stats")
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 12, 14, 12)
        row.setSpacing(10)
        self.before = self._column(row, "Before")
        arrow = QLabel()
        arrow.setPixmap(icon_pixmap("arrow-right", "text.muted", 14))
        row.addWidget(arrow, 0, Qt.AlignmentFlag.AlignBottom)
        self.after = self._column(row, "After")
        row.addStretch(1)
        self.saved = self._column(row, "Saved")
        self.saved.setProperty("tone", "highlight")

    @staticmethod
    def _column(row, caption):
        column = QVBoxLayout()
        column.setSpacing(0)
        column.addWidget(label(caption, "caption"))
        value = label("—", "stat")
        column.addWidget(value)
        row.addLayout(column)
        return value

    def set_values(self, before_bytes, after_bytes):
        self.before.setText(format_bytes(before_bytes))
        self.after.setText(format_bytes(after_bytes))
        saved = 0 if before_bytes <= 0 else max(0, round(100 * (1 - after_bytes / before_bytes)))
        self.saved.setText(f"{saved}%")
        repolish(self.saved)


class ToolCard(QFrame):
    """Clickable home-page card for a tool (DESIGN.md §7.10)."""

    clicked = Signal()

    def __init__(self, name, description, illustration, parent=None):
        super().__init__(parent)
        self.setObjectName("ToolCard")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(240, 176)
        self.setMaximumWidth(320)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(color("shadow"))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 18)
        layout.setSpacing(6)
        badge = QFrame()
        badge.setObjectName("ToolCardIcon")
        badge.setFixedSize(48, 48)
        badge_layout = QVBoxLayout(badge)
        badge_layout.setContentsMargins(0, 0, 0, 0)
        art = QLabel()
        art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        art.setPixmap(illustration)
        badge_layout.addWidget(art)
        layout.addWidget(badge)
        layout.addSpacing(8)
        layout.addWidget(label(name, "section"))
        layout.addWidget(label(description, "subtitle", word_wrap=True))
        layout.addStretch(1)
        layout.addWidget(label("Open tool  →", "link"))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
