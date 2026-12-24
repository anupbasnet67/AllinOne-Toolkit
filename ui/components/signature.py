"""Signature capture: draw with the mouse/touchpad/pen, or upload a photo of a signature (DESIGN.md §7.14)."""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QDialog, QFileDialog, QHBoxLayout, QLabel, QStackedLayout, QVBoxLayout, QWidget

from apps.pdf_filler.filler_logic import INKS, Signature, paint_signature, signature_from_image
from ui.assets import IMAGE_FILTER
from ui.theme import color

from .basics import button, label
from .controls import SegmentedControl, StatusBanner


def signature_pixmap(signature, width, height, ink="black"):
    """A transparent pixmap with the signature fitted inside width × height (for previews)."""
    ratio = 2.0  # crisp on high-DPI screens
    pixmap = QPixmap(int(width * ratio), int(height * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)
    if signature is None:
        return pixmap
    w = min(width, height * signature.aspect)
    h = w / signature.aspect
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    paint_signature(painter, signature, QRectF((width - w) / 2, (height - h) / 2, w, h), INKS[ink])
    painter.end()
    return pixmap


class SignaturePad(QWidget):
    """A sheet of paper to sign on. Strokes are kept in widget coordinates."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(460, 180)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.strokes = []
        self._current = None

    def clear(self):
        self.strokes = []
        self.update()
        self.changed.emit()

    def is_empty(self):
        return not any(len(s) > 1 for s in self.strokes)

    def signature(self):
        return Signature.from_strokes([s for s in self.strokes if len(s) > 1])

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            point = event.position()
            self._current = [(point.x(), point.y())]
            self.strokes.append(self._current)
            self.update()

    def mouseMoveEvent(self, event):
        if self._current is not None:
            point = event.position()
            last = self._current[-1]
            if abs(point.x() - last[0]) + abs(point.y() - last[1]) >= 1.5:
                self._current.append((point.x(), point.y()))
                self.update()

    def mouseReleaseEvent(self, event):
        if self._current is not None:
            if len(self._current) == 1:  # a tap: a dot
                x, y = self._current[0]
                self._current.append((x + 0.5, y))
            self._current = None
            self.update()
            self.changed.emit()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(color("border.strong"), 1))
        painter.setBrush(QColor("white"))  # paper
        painter.drawRoundedRect(rect, 8, 8)
        baseline = rect.top() + rect.height() * 0.72
        painter.setPen(QPen(color("border.strong"), 1))
        painter.drawLine(QPointF(rect.left() + 28, baseline), QPointF(rect.right() - 28, baseline))
        painter.setPen(QPen(color("text.muted"), 1.5))
        painter.drawText(QRectF(rect.left() + 28, baseline - 26, 20, 22), Qt.AlignmentFlag.AlignLeft, "×")
        if self.is_empty() and self._current is None:
            painter.setPen(color("text.muted"))
            painter.drawText(rect.adjusted(0, 0, 0, -rect.height() * 0.35), Qt.AlignmentFlag.AlignCenter,
                             "Sign here with your mouse, touchpad or pen")
        pen = QPen(QColor(INKS["black"]), 2.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for stroke in self.strokes:
            if len(stroke) < 2:
                continue
            path = QPainterPath(QPointF(*stroke[0]))
            for x, y in stroke[1:]:
                path.lineTo(x, y)
            painter.drawPath(path)


class SignatureDialog(QDialog):
    """Draw or upload a signature. After exec() == Accepted, `signature` holds it."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add your signature")
        self.setModal(True)
        self.signature = None
        self._photo = None

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        root.addWidget(label("Add your signature", "title"))
        root.addWidget(label("It’s saved only on this computer, so you can sign the next PDF in one click.",
                             "caption", word_wrap=True))
        self.mode = SegmentedControl(["Draw", "Upload photo"])
        self.mode.changed.connect(self._mode_changed)
        root.addWidget(self.mode)

        holder = QWidget()
        self.stack = QStackedLayout(holder)
        self.pad = SignaturePad()
        self.pad.changed.connect(self._refresh)
        self.stack.addWidget(self.pad)
        upload = QWidget()
        column = QVBoxLayout(upload)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(10)
        self.preview = QLabel()
        self.preview.setObjectName("SignaturePreview")
        self.preview.setMinimumSize(460, 140)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self.preview)
        row = QHBoxLayout()
        choose = button("Choose photo…", "secondary", "image", "A photo or scan of your signature on white paper")
        choose.clicked.connect(self.choose_photo)
        row.addWidget(choose)
        row.addWidget(label("Sign on white paper, take a photo, and choose it. The paper is removed automatically.",
                            "caption", word_wrap=True), 1)
        column.addLayout(row)
        self.stack.addWidget(upload)
        root.addWidget(holder)

        self.banner = StatusBanner()
        root.addWidget(self.banner)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.clear_button = button("Clear", "ghost", "undo", "Start over")
        self.clear_button.clicked.connect(self.pad.clear)
        actions.addWidget(self.clear_button)
        actions.addStretch(1)
        cancel = button("Cancel", "secondary")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.use_button = button("Use signature", "primary", "success")
        self.use_button.clicked.connect(self._use)
        actions.addWidget(self.use_button)
        root.addLayout(actions)
        self._refresh()

    def _mode_changed(self, index):
        self.stack.setCurrentIndex(index)
        self.banner.hide()
        self._refresh()

    def choose_photo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose a photo of your signature", "", IMAGE_FILTER)
        if path:
            self.load_photo(path)

    def load_photo(self, path):
        try:
            self._photo = signature_from_image(path)
        except ValueError as error:
            self._photo = None
            self.banner.show_message("warning", str(error))
        except Exception:
            self._photo = None
            self.banner.show_message("danger", "Couldn’t open that image. Try a JPG or PNG photo.")
        else:
            self.banner.hide()
        self._refresh()

    def current(self):
        return self.pad.signature() if self.mode.current() == 0 else self._photo

    def _use(self):
        self.signature = self.current()
        if self.signature is not None:
            self.accept()

    def _refresh(self):
        drawing = self.mode.current() == 0
        self.clear_button.setVisible(drawing)
        self.clear_button.setEnabled(not self.pad.is_empty())
        if not drawing:
            if self._photo:
                self.preview.setPixmap(signature_pixmap(self._photo, 440, 130))
            else:
                self.preview.setText("No photo chosen yet")  # (setText clears any pixmap)
        self.use_button.setEnabled(self.current() is not None)
