"""Image surfaces: drop zone, checkerboard image well, and a shared drag-and-drop base."""

import os

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFileDialog, QFrame, QLabel, QVBoxLayout, QWidget

from ui.assets import IMAGE_FILTER, SUPPORTED_LABEL, icon_pixmap
from ui.theme import color, repolish

from .basics import button, format_bytes, label

_checker_cache = {}


def checker_brush():
    """8px checkerboard brush that shows transparency (DESIGN.md §7.6)."""
    key = (color("checker.a").name(), color("checker.b").name())
    if key not in _checker_cache:
        tile = QPixmap(16, 16)
        tile.fill(color("checker.a"))
        p = QPainter(tile)
        p.fillRect(0, 0, 8, 8, color("checker.b"))
        p.fillRect(8, 8, 8, 8, color("checker.b"))
        p.end()
        _checker_cache[key] = QBrush(tile)
    return _checker_cache[key]


def draw_checker(painter, rect):
    painter.save()
    painter.setBrushOrigin(rect.topLeft())
    painter.fillRect(rect, checker_brush())
    painter.restore()


def fit_rect(source_size, bounds, scale=1.0):
    """Largest rect with source aspect ratio centered in bounds (times scale)."""
    if source_size.width() <= 0 or source_size.height() <= 0:
        return QRectF()
    factor = min(bounds.width() / source_size.width(), bounds.height() / source_size.height()) * scale
    w, h = source_size.width() * factor, source_size.height() * factor
    return QRectF(bounds.center().x() - w / 2, bounds.center().y() - h / 2, w, h)


class DropSurface(QWidget):
    """Custom-painted widget that accepts dropped image files and paints a sunken rounded well."""

    file_dropped = Signal(str)
    RADIUS = 6

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.drag_active = False

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.drag_active = True
            self.update()
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self.drag_active = False
        self.update()

    def dropEvent(self, event):
        self.drag_active = False
        self.update()
        urls = event.mimeData().urls()
        if urls:
            self.file_dropped.emit(urls[0].toLocalFile())
            event.acceptProposedAction()

    def well_path(self):
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
        return path

    def paint_well(self, painter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(self.well_path(), color("accent.subtle" if self.drag_active else "bg.sunken"))

    def paint_drag_border(self, painter):
        if not self.drag_active:
            return
        pen = QPen(color("accent"), 2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), self.RADIUS, self.RADIUS)


class ImageWell(DropSurface):
    """Shows a pixmap with aspect ratio kept, on a checkerboard; empty state otherwise."""

    def __init__(self, empty_text="No image yet", inset=12, parent=None):
        super().__init__(parent)
        self.empty_text = empty_text
        self.inset = inset
        self.pixmap = QPixmap()

    def set_pixmap(self, pixmap):
        self.pixmap = pixmap
        self.update()

    def clear(self):
        self.pixmap = QPixmap()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        self.paint_well(painter)
        painter.setClipPath(self.well_path())
        bounds = QRectF(self.rect()).adjusted(self.inset, self.inset, -self.inset, -self.inset)
        if self.pixmap.isNull():
            glyph = icon_pixmap("image", "text.muted", 28)
            top = bounds.center().y() - 24
            painter.drawPixmap(QPointF(bounds.center().x() - 14, top), glyph)
            painter.setPen(color("text.muted"))
            painter.drawText(QRectF(bounds.left(), top + 34, bounds.width(), 20),
                             Qt.AlignmentFlag.AlignHCenter, self.empty_text)
        else:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            target = fit_rect(self.pixmap.size(), bounds).toAlignedRect()
            draw_checker(painter, target)
            painter.drawPixmap(target, self.pixmap)
        self.paint_drag_border(painter)


class DropZone(QFrame):
    """Empty-state drop target with a browse button (DESIGN.md §7.5).

    Single mode emits file_selected(path); multiple mode emits files_selected([paths]).
    """

    file_selected = Signal(str)
    files_selected = Signal(list)

    def __init__(self, title="Drop an image here", multiple=False, file_filter=IMAGE_FILTER,
                 formats_label=SUPPORTED_LABEL, parent=None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_text = title
        self.multiple = multiple
        self.file_filter = file_filter

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.addStretch(1)
        self.glyph = QLabel()
        self.glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.glyph)
        layout.addSpacing(4)
        self.title = label(title, "dropTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title)
        or_label = label("or", "caption")
        or_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(or_label)
        browse = button("Browse files", "secondary", "folder",
                        "Choose images (Ctrl+O)" if multiple else "Open an image (Ctrl+O)")
        browse.clicked.connect(self.browse)
        layout.addWidget(browse, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(4)
        formats = label(formats_label, "caption")
        formats.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(formats)
        layout.addStretch(1)
        self._set_drag(False)

    def browse(self):
        if self.multiple:
            paths, _ = QFileDialog.getOpenFileNames(self.window(), "Choose images", "", self.file_filter)
            if paths:
                self.files_selected.emit(paths)
            return
        path, _ = QFileDialog.getOpenFileName(self.window(), "Open image", "", self.file_filter)
        if path:
            self.file_selected.emit(path)

    def _set_drag(self, active):
        self.setProperty("state", "drag" if active else "")
        repolish(self)
        self.glyph.setPixmap(icon_pixmap("upload", "accent" if active else "text.muted", 40))
        self.title.setText("Release to open" if active else self.title_text)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.browse()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self._set_drag(True)
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self._set_drag(False)

    def dropEvent(self, event):
        self._set_drag(False)
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            if self.multiple:
                self.files_selected.emit(paths)
            else:
                self.file_selected.emit(paths[0])
            event.acceptProposedAction()


def describe_image(path, pixmap):
    """'1920 × 1080 · 2.4 MB' meta line for a loaded image."""
    size = os.path.getsize(path) if path and os.path.exists(path) else 0
    return f"{pixmap.width()} × {pixmap.height()} px · {format_bytes(size)}"
