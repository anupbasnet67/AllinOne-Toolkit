"""Fill PDF page (DESIGN.md §8.6).

Open a PDF → click anywhere on a page to type (or drag a box for wrapping text) → add marks,
dates and your signature → move, resize, restyle or delete → Save PDF. Text clicked near a
blank line snaps onto it. Fillable PDFs get their form fields highlighted to type straight into.
"""

import os
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, QSettings, QSize, Qt, QThread, QThreadPool
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPainterPath, QPen, QPixmap, QTextCursor, QTransform
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import (
    QFileDialog, QGraphicsItem, QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene, QGraphicsTextItem,
    QGraphicsView, QDialog, QHBoxLayout, QLabel, QMessageBox, QStyle, QVBoxLayout, QWidget,
)

from apps.pdf_filler.filler_logic import (
    DEFAULT_SIZE, INKS, MIN_BOX_WIDTH, SIGNATURE_WIDTH, SIZES, Mark, PdfFillerProcessor, Signature, ink_font,
    paint_signature, snap_to_line, symbol_path, symbol_pen, text_metrics, today_text,
)
from apps.pdf_toolkit.toolkit_logic import PdfOpenError
from ui.components import (
    DropZone, JobRunner, SegmentedControl, SignatureDialog, ToolPage, button, format_bytes, label, signature_pixmap,
)
from ui.theme import color, repolish

TOOLS = [("Text", "text"), ("Check ✓", "check"), ("Cross ✗", "cross"), ("Date", "date"), ("Sign", "sign")]
TOOL_HINTS = {
    "text": "Click to type on one line, or drag a box for a paragraph that wraps. "
            "Click near a blank line and the text sits on it.",
    "sign": "Click where you want to sign. Drag the corner of your signature to resize it.",
    "check": "Click a box on the page to tick it.",
    "cross": "Click a box on the page to cross it.",
    "date": f"Click to add today’s date ({today_text()}).",
}
INK_CHOICES = [("Black", "black"), ("Blue", "blue")]
PAGE_GAP = 24.0
ZOOM_STEPS = (0.5, 0.67, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
FILE_FILTER = "PDF documents (*.pdf)"
SETTINGS = ("AllinOne-Toolkit", "Fill PDF")  # QSettings scope; tests point this elsewhere
SIGNATURE_KEY = "signature"
DRAG_START = 6  # screen pixels before a press becomes a drawn box
HANDLE_MARGIN = 10.0  # points outside a mark that still belong to it, so its resize handle can be grabbed


def render_pages(path, scale, progress):
    """Worker: render every page as a white-backed grayscale image (for display and line snapping)."""
    document = QPdfDocument()
    document.load(path)
    for index in range(document.pageCount()):
        points = document.pagePointSize(index)
        size = QSize(max(1, round(points.width() * scale)), max(1, round(points.height() * scale)))
        page = document.render(index, size)
        image = QImage(size, QImage.Format.Format_RGB32)
        image.fill(QColor("white"))  # PDF pages render transparent; paper is white
        painter = QPainter(image)
        painter.drawImage(0, 0, page)
        painter.end()
        progress(index, image)
    document.close()


def _outline(painter, rect):
    pen = QPen(color("accent"), 1.25)
    pen.setCosmetic(True)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(rect, 2, 2)


def _plain_option(option):
    """A copy of the style option without the default dashed selection/focus box."""
    option.state &= ~(QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_HasFocus)
    return option


# ----- scene items -----
class PageItem(QGraphicsRectItem):
    """A white page. Marks and fields are its children, so their positions are page points."""

    def __init__(self, index, width, height):
        super().__init__(0, 0, width, height)
        self.index = index
        self.image = None
        self.scale_factor = 1.0
        self.setBrush(QColor("white"))
        pen = QPen(color("border.strong"), 1)
        pen.setCosmetic(True)
        self.setPen(pen)
        self.pixmap = QGraphicsPixmapItem(self)
        self.pixmap.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.pixmap.setZValue(-1)

    def set_image(self, image, scale):
        self.image, self.scale_factor = image.convertToFormat(QImage.Format.Format_Grayscale8), scale
        self.pixmap.setPixmap(QPixmap.fromImage(image))
        self.pixmap.setScale(1 / scale)


class _MarkMixin:
    """Shared behavior of things the user added: stay on their page, report moves, resize by a handle."""

    _resizing = False

    def _init_mark(self, page):
        self.page = page
        self.setAcceptHoverEvents(True)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable
                      | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
                      | QGraphicsItem.GraphicsItemFlag.ItemIsFocusable
                      | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    def content_rect(self):
        return self.boundingRect()

    def _clamp(self, pos):
        bounds = self.page.rect()
        size = self.content_rect()
        x = min(max(pos.x(), 0), max(0, bounds.width() - size.width()))
        y = min(max(pos.y(), 0), max(0, bounds.height() - size.height()))
        return QPointF(x, y)

    def _grab(self):
        """Handle size in item units: about 7 screen pixels whatever the zoom."""
        views = self.scene().views() if self.scene() else []
        return 7 / (views[0].transform().m11() if views else 1)

    # Subclasses: in_handle(pos) and resize_to(pos), plus the resize cursor.
    def hoverMoveEvent(self, event):
        self.setCursor(self.handle_cursor if self.in_handle(event.pos()) else self.normal_cursor())
        super().hoverMoveEvent(event)

    def normal_cursor(self):
        return Qt.CursorShape.SizeAllCursor

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.in_handle(event.pos()):
            self._resizing = True
            self._size_before = self.size_key()
            self.owner.begin_change()
            self.scene().clearSelection()
            self.setSelected(True)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._resizing:
            self.resize_to(event.pos())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._resizing:
            self._resizing = False
            self.owner.finish_resize(self.size_key() != self._size_before)
            event.accept()
            return
        super().mouseReleaseEvent(event)


def _handle_mark(painter, rect):
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color("accent"))
    painter.drawRoundedRect(rect, 1.5, 1.5)


class TextMarkItem(_MarkMixin, QGraphicsTextItem):
    def __init__(self, owner, page, mark):
        super().__init__()
        self.owner = owner
        self._init_mark(page)
        self.setParentItem(page)
        self.document().setDocumentMargin(0)
        self.ink = mark.ink
        self.box_width = mark.width
        self.setTextWidth(mark.width if mark.width else -1)
        self.set_size(mark.size)
        self.setPlainText(mark.text)
        self.setPos(mark.x, mark.y)
        self._text_before = mark.text

    @property
    def kind(self):
        return "text"

    handle_cursor = Qt.CursorShape.SizeHorCursor

    def normal_cursor(self):
        return Qt.CursorShape.IBeamCursor if self.editing() else Qt.CursorShape.SizeAllCursor

    def content_rect(self):
        return QGraphicsTextItem.boundingRect(self)

    def boundingRect(self):
        return self.content_rect().adjusted(0, 0, HANDLE_MARGIN, 0)

    # QGraphicsTextItem hit-tests against its text only; include the handle margin.
    def shape(self):
        path = QPainterPath()
        path.addRect(self.boundingRect())
        return path

    def contains(self, point):
        return self.boundingRect().contains(point)

    def in_handle(self, pos):
        rect = self.content_rect()
        return (self.isSelected() or self.editing()) and abs(pos.x() - rect.right()) <= self._grab() \
            and rect.top() <= pos.y() <= rect.bottom()

    def size_key(self):
        return self.box_width

    def resize_to(self, pos):
        limit = self.page.rect().width() - self.x()
        self.set_box_width(min(limit, max(MIN_BOX_WIDTH, pos.x())))

    def set_box_width(self, width):
        self.prepareGeometryChange()
        self.box_width = width
        self.setTextWidth(width if width else -1)

    def set_size(self, size):
        self.size = size
        self.setFont(ink_font(size))
        self.setDefaultTextColor(QColor(INKS[self.ink]))

    def set_ink(self, ink):
        self.ink = ink
        self.setDefaultTextColor(QColor(INKS[ink]))

    def editing(self):
        return bool(self.textInteractionFlags() & Qt.TextInteractionFlag.TextEditable)

    def start_editing(self, at_end=True):
        self._text_before = self.toPlainText()
        self.owner.begin_change()
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        if at_end:
            cursor = self.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.setTextCursor(cursor)

    def stop_editing(self):
        if not self.editing():
            return
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        self.owner.finish_text_edit(self, self._text_before)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        if event.reason() != Qt.FocusReason.PopupFocusReason:  # e.g. the right-click menu
            self.stop_editing()

    def mouseDoubleClickEvent(self, event):
        if not self.editing():
            self.start_editing(at_end=False)
        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):
        if self.editing() and event.key() == Qt.Key.Key_Escape:
            self.clearFocus()
            return
        super().keyPressEvent(event)
        self.setPos(self._clamp(self.pos()))  # stay on the page as the text grows

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self.page is not None:
            return self._clamp(value)
        return super().itemChange(change, value)

    def paint(self, painter, option, widget=None):
        super().paint(painter, _plain_option(option), widget)
        if self.isSelected() or self.editing():
            rect = self.content_rect()
            _outline(painter, rect.adjusted(-2, -1, 2, 1))
            grab = self._grab()
            _handle_mark(painter, QRectF(rect.right() + 2 - grab * 0.3, rect.center().y() - grab, grab * 0.6, grab * 2))

    def to_mark(self):
        return Mark(self.page.index, "text", self.x(), self.y(), self.toPlainText(), self.size, self.ink,
                    width=self.box_width)


class SymbolMarkItem(_MarkMixin, QGraphicsItem):
    def __init__(self, owner, page, mark):
        self.kind, self.size, self.ink = mark.kind, mark.size, mark.ink  # before Qt can ask for boundingRect
        self.page = None
        super().__init__(page)
        self.owner = owner
        self._init_mark(page)
        self.setPos(mark.x, mark.y)

    def set_size(self, size):
        self.prepareGeometryChange()
        self.size = size
        self.update()

    def set_ink(self, ink):
        self.ink = ink
        self.update()

    def in_handle(self, pos):
        return False

    def boundingRect(self):
        return QRectF(0, 0, self.size, self.size)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(symbol_pen(self.size, INKS[self.ink]))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(symbol_path(self.kind, self.size))
        if self.isSelected():
            _outline(painter, self.boundingRect().adjusted(-2, -2, 2, 2))

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self.page is not None:
            return self._clamp(value)
        return super().itemChange(change, value)

    def to_mark(self):
        return Mark(self.page.index, self.kind, self.x(), self.y(), size=self.size, ink=self.ink)


class SignatureItem(_MarkMixin, QGraphicsItem):
    """A placed signature: drag to move, drag the bottom-right corner to resize (keeps its shape)."""

    kind = "signature"
    handle_cursor = Qt.CursorShape.SizeFDiagCursor

    def __init__(self, owner, page, mark):
        self.signature, self.width, self.ink = mark.signature, mark.width, mark.ink  # before boundingRect
        self.page = None
        super().__init__(page)
        self.owner = owner
        self._init_mark(page)
        self.setPos(mark.x, mark.y)

    @property
    def height(self):
        return self.width / self.signature.aspect

    def content_rect(self):
        return QRectF(0, 0, self.width, self.height)

    def boundingRect(self):
        return self.content_rect().adjusted(0, 0, HANDLE_MARGIN, HANDLE_MARGIN)

    def in_handle(self, pos):
        grab = self._grab() * 1.4
        return self.isSelected() and self.width - grab <= pos.x() <= self.width + grab \
            and self.height - grab <= pos.y() <= self.height + grab

    def size_key(self):
        return self.width

    def resize_to(self, pos):
        bounds = self.page.rect()
        limit = min(bounds.width() - self.x(), (bounds.height() - self.y()) * self.signature.aspect)
        self.set_width(min(limit, max(30.0, pos.x(), pos.y() * self.signature.aspect)))

    def set_width(self, width):
        self.prepareGeometryChange()
        self.width = width
        self.update()

    def set_ink(self, ink):
        self.ink = ink
        self.update()

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        paint_signature(painter, self.signature, self.content_rect(), INKS[self.ink])
        if self.isSelected():
            rect = self.content_rect()
            _outline(painter, rect.adjusted(-2, -2, 2, 2))
            grab = self._grab()
            _handle_mark(painter, QRectF(rect.right() - grab * 0.4, rect.bottom() - grab * 0.4, grab, grab))

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self.page is not None:
            return self._clamp(value)
        return super().itemChange(change, value)

    def to_mark(self):
        return Mark(self.page.index, "signature", self.x(), self.y(), ink=self.ink, width=self.width,
                    signature=self.signature)


def _field_brush(focused):
    tint = QColor(color("highlight"))
    tint.setAlpha(70 if focused else 38)
    return QBrush(tint)


class FieldTextItem(QGraphicsTextItem):
    """An existing PDF text field: always ready to type into."""

    def __init__(self, owner, page, info):
        super().__init__(page)
        self.owner, self.info = owner, info
        x, y, w, h = info.rect
        self.box = QRectF(0, 0, w, h)
        self.setPos(x, y)
        size = info.font_size or (10 if info.multiline else min(12, max(6, h * 0.65)))
        self.document().setDocumentMargin(2)
        self.setFont(ink_font(size))
        self.setDefaultTextColor(QColor(INKS["black"]))
        self.setTextWidth(w)
        self.setPlainText(info.value)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.setToolTip(info.name)
        self._before = info.value

    def boundingRect(self):
        return self.box.united(super().boundingRect())

    def value(self):
        return self.toPlainText()

    def set_value(self, value):
        self.setPlainText(value)

    def paint(self, painter, option, widget=None):
        focused = self.hasFocus()
        painter.fillRect(self.box, _field_brush(focused))
        pen = QPen(color("highlight") if focused else color("border.strong"), 1)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawRect(self.box)
        painter.save()
        painter.setClipRect(self.box.adjusted(0, 0, 0, 0 if self.info.multiline else 4))
        super().paint(painter, _plain_option(option), widget)
        painter.restore()

    def focusInEvent(self, event):
        self._before = self.value()
        self.owner.begin_change()
        super().focusInEvent(event)
        self.owner.reveal(self)

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.owner.finish_field_edit(self._before != self.value())

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.owner.focus_next_field(self, -1 if key == Qt.Key.Key_Backtab else 1)
            return
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not self.info.multiline:
            self.owner.focus_next_field(self, 1)
            return
        if key == Qt.Key.Key_Escape:
            self.clearFocus()
            return
        super().keyPressEvent(event)


class FieldCheckItem(QGraphicsItem):
    """An existing PDF checkbox: click to toggle."""

    def __init__(self, owner, page, info):
        super().__init__(page)
        self.owner, self.info = owner, info
        x, y, w, h = info.rect
        self.box = QRectF(0, 0, w, h)
        self.setPos(x, y)
        self.checked = info.value == "on"
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsFocusable)
        self.setToolTip(info.name)

    def boundingRect(self):
        return self.box

    def value(self):
        return "on" if self.checked else ""

    def set_value(self, value):
        self.checked = value == "on"
        self.update()

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.box, _field_brush(self.hasFocus()))
        pen = QPen(color("border.strong"), 1)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawRect(self.box)
        if self.checked:
            side = min(self.box.width(), self.box.height())
            painter.save()
            painter.translate((self.box.width() - side) / 2, (self.box.height() - side) / 2)
            painter.setPen(symbol_pen(side, INKS["black"]))
            painter.drawPath(symbol_path("check", side))
            painter.restore()

    def toggle(self):
        self.owner.begin_change()
        self.checked = not self.checked
        self.update()
        self.owner.finish_field_edit(True)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus()
            self.toggle()
            event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            self.toggle()
        elif event.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            self.owner.focus_next_field(self, -1 if event.key() == Qt.Key.Key_Backtab else 1)
        else:
            super().keyPressEvent(event)


# ----- the view -----
class FillView(QGraphicsView):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.setObjectName("FillView")
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                            | QPainter.RenderHint.TextAntialiasing)
        self.setBackgroundBrush(color("bg.sunken"))
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._press_positions = {}
        self._draw = None  # (page, press point in page coords, press viewport pos, band item)

    def mousePressEvent(self, event):
        scene = self.scene()
        focus = scene.focusItem() if scene else None
        item = self.itemAt(event.position().toPoint())
        on_page = isinstance(item, PageItem) or (item is not None and isinstance(item.parentItem(), PageItem)
                                                 and isinstance(item, QGraphicsPixmapItem))
        if event.button() == Qt.MouseButton.LeftButton and on_page:
            typing = isinstance(focus, FieldTextItem) or (isinstance(focus, TextMarkItem) and focus.editing())
            if typing:
                focus.clearFocus()  # the click just finishes typing
                scene.clearSelection()
                event.accept()
                return
            page = item if isinstance(item, PageItem) else item.parentItem()
            scene.clearSelection()
            point = page.mapFromScene(self.mapToScene(event.position().toPoint()))
            self._draw = [page, point, event.position().toPoint(), None]  # click or box: decided on release
            event.accept()
            return
        super().mousePressEvent(event)
        self._press_positions = {i: i.pos() for i in scene.selectedItems()} if scene else {}

    def mouseMoveEvent(self, event):
        if self._draw is not None:
            page, start, press, band = self._draw
            far = (event.position().toPoint() - press).manhattanLength() >= DRAG_START
            if band is None and far and self.owner.current_tool() == "text":
                band = QGraphicsRectItem(page)
                pen = QPen(color("accent"), 1.25, Qt.PenStyle.DashLine)
                pen.setCosmetic(True)
                band.setPen(pen)
                tint = QColor(color("accent"))
                tint.setAlpha(18)
                band.setBrush(tint)
                self._draw[3] = band
            if band is not None:
                end = page.mapFromScene(self.mapToScene(event.position().toPoint()))
                bounds = page.rect()
                end = QPointF(min(max(end.x(), 0), bounds.width()), min(max(end.y(), 0), bounds.height()))
                band.setRect(QRectF(start, end).normalized())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._draw is not None and event.button() == Qt.MouseButton.LeftButton:
            page, start, _, band = self._draw
            self._draw = None
            if band is not None:
                rect = band.rect()
                self.scene().removeItem(band)
                self.owner.place_box(page, rect)
            else:
                self.owner.place(page, start)
            event.accept()
            return
        super().mouseReleaseEvent(event)
        moved = [i for i, pos in self._press_positions.items() if i.scene() and i.pos() != pos]
        if moved:
            self.owner.record_move({i: p for i, p in self._press_positions.items()})
        self._press_positions = {}

    def keyPressEvent(self, event):
        scene = self.scene()
        focus = scene.focusItem() if scene else None
        typing = isinstance(focus, FieldTextItem) or (isinstance(focus, TextMarkItem) and focus.editing())
        if typing or isinstance(focus, FieldCheckItem):
            super().keyPressEvent(event)
            return
        key, mods = event.key(), event.modifiers()
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.owner.delete_selected()
        elif key == Qt.Key.Key_Z and mods & Qt.KeyboardModifier.ControlModifier:
            self.owner.undo()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            selected = [i for i in scene.selectedItems() if isinstance(i, TextMarkItem)]
            if len(selected) == 1:
                selected[0].start_editing()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            step = 10 if mods & Qt.KeyboardModifier.ShiftModifier else 1
            dx = {Qt.Key.Key_Left: -step, Qt.Key.Key_Right: step}.get(key, 0)
            dy = {Qt.Key.Key_Up: -step, Qt.Key.Key_Down: step}.get(key, 0)
            self.owner.nudge(dx, dy)
        else:
            super().keyPressEvent(event)

    def focusNextPrevChild(self, forward):
        """Tab inside a form field moves to the next field instead of leaving the view."""
        focus = self.scene().focusItem() if self.scene() else None
        if isinstance(focus, (FieldTextItem, FieldCheckItem)):
            self.owner.focus_next_field(focus, 1 if forward else -1)
            return True
        return super().focusNextPrevChild(forward)

    def wheelEvent(self, event):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.owner.zoom_by(1 if event.angleDelta().y() > 0 else -1)
            event.accept()
            return
        super().wheelEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.owner.view_resized()


# ----- the tool page -----
class PdfFillerPage(ToolPage):
    name = "Fill PDF"
    subtitle = "Type on any PDF (forms, worksheets, applications) right where the blanks are."
    description = "Click anywhere on a PDF and type. Fill forms without the layout falling apart."
    icon_name = "pen"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.processor = PdfFillerProcessor()
        self.document = None
        self.pages = []
        self.fields = []
        self._history = []
        self._pending = None  # snapshot taken when a change began (typing, field edit)
        self._dirty = False
        self._busy = False
        self._fit = True
        self.zoom = 1.0
        self.text_size = DEFAULT_SIZE
        self.signature = self._load_signature()
        pool = QThreadPool(self)
        pool.setMaxThreadCount(max(2, QThread.idealThreadCount() - 1))
        self.pool = pool
        self.jobs = JobRunner(pool)
        self._render_token = 0

        self._build_workspace()
        self._build_inspector()
        self._refresh()

    # ----- layout -----
    def _build_workspace(self):
        self.drop_zone = DropZone("Drop a PDF to fill in", multiple=False, file_filter=FILE_FILTER,
                                  formats_label="PDF forms, worksheets, applications…")
        self.drop_zone.file_selected.connect(self.load)

        self.viewer = QWidget()
        column = QVBoxLayout(self.viewer)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.open_button = button("Open PDF", "secondary", "folder", "Open a different PDF (Ctrl+O)")
        self.open_button.clicked.connect(self.open_file)
        toolbar.addWidget(self.open_button)
        self.undo_button = button("", "icon", "undo", "Undo (Ctrl+Z)")
        self.undo_button.clicked.connect(self.undo)
        toolbar.addWidget(self.undo_button)
        toolbar.addSpacing(8)
        hint = label("Click to type · double-click to edit", "caption")
        hint.setToolTip("Click the page to add text · drag to move · double-click to edit · "
                        "Del removes · arrow keys nudge · Ctrl+scroll zooms")
        toolbar.addWidget(hint)
        toolbar.addStretch(1)
        self.zoom_out = button("−", "ghost", tooltip="Zoom out (Ctrl+scroll)")
        self.zoom_label = label("100%", "caption")
        self.zoom_in = button("+", "ghost", tooltip="Zoom in (Ctrl+scroll)")
        self.fit_button = button("Fit width", "ghost", tooltip="Fit the page width")
        self.zoom_out.clicked.connect(lambda: self.zoom_by(-1))
        self.zoom_in.clicked.connect(lambda: self.zoom_by(1))
        self.fit_button.clicked.connect(self.fit_width)
        for widget in (self.zoom_out, self.zoom_label, self.zoom_in, self.fit_button):
            toolbar.addWidget(widget)
        column.addLayout(toolbar)

        self.scene = QGraphicsScene(self)
        self.scene.selectionChanged.connect(self._selection_changed)
        self.view = FillView(self)
        self.view.setScene(self.scene)
        column.addWidget(self.view, 1)

        self.workspace_stack.addWidget(self.drop_zone)
        self.workspace_stack.addWidget(self.viewer)

    def _build_inspector(self):
        # First, because for a fillable PDF it's what matters most; hidden otherwise.
        self.fields_section = self.inspector.add_section("Form fields")
        self.fields_text = label("", "caption", word_wrap=True)
        self.fields_section.body.addWidget(self.fields_text)
        self.first_field_button = button("Go to first field", "secondary", "arrow-right",
                                         "Jump to the first fillable field (then Tab moves to the next)")
        self.first_field_button.clicked.connect(lambda: self.focus_next_field(None, 1))
        self.fields_section.body.addWidget(self.first_field_button)

        self.add_section = add = self.inspector.add_section("Click to add")
        self.tool_control = SegmentedControl([n for n, _ in TOOLS], columns=3)
        self.tool_control.changed.connect(self._refresh)
        add.body.addWidget(self.tool_control)
        self.tool_hint = label("", "caption", word_wrap=True)
        add.body.addWidget(self.tool_hint)
        add.body.addWidget(label("Snap to blank lines", "label"))
        self.snap_control = SegmentedControl(["On", "Off"])
        add.body.addWidget(self.snap_control)

        self.signature_section = self.inspector.add_section("Your signature")
        self.signature_preview = QLabel()
        self.signature_preview.setObjectName("SignatureThumb")
        self.signature_preview.setFixedHeight(72)
        self.signature_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.signature_section.body.addWidget(self.signature_preview)
        self.signature_caption = label("", "caption", word_wrap=True)
        self.signature_section.body.addWidget(self.signature_caption)
        signature_row = QHBoxLayout()
        signature_row.setSpacing(8)
        self.signature_button = button("Add signature…", "secondary", "pen", "Draw your signature or upload a photo of it")
        self.signature_button.clicked.connect(self.edit_signature)
        self.forget_button = button("Forget", "ghost", "trash", "Remove the saved signature from this computer")
        self.forget_button.clicked.connect(self.forget_signature)
        signature_row.addWidget(self.signature_button, 1)
        signature_row.addWidget(self.forget_button)
        self.signature_section.body.addLayout(signature_row)

        style = self.inspector.add_section("Text style")
        style.body.addWidget(label("Size", "label"))
        size_row = QHBoxLayout()
        size_row.setSpacing(8)
        self.smaller = button("A−", "secondary", tooltip="Smaller text")
        self.bigger = button("A+", "secondary", tooltip="Bigger text")
        self.size_label = label(f"{self.text_size} pt", "body")
        self.smaller.clicked.connect(lambda: self.change_size(-1))
        self.bigger.clicked.connect(lambda: self.change_size(1))
        size_row.addWidget(self.smaller)
        size_row.addWidget(self.size_label, 1, Qt.AlignmentFlag.AlignCenter)
        size_row.addWidget(self.bigger)
        style.body.addLayout(size_row)
        style.body.addWidget(label("Ink", "label"))
        self.ink_control = SegmentedControl([n for n, _ in INK_CHOICES])
        self.ink_control.changed.connect(self._ink_changed)
        style.body.addWidget(self.ink_control)
        self.style_hint = label("", "caption", word_wrap=True)
        style.body.addWidget(self.style_hint)

        self.clear_button = button("Clear", "ghost", "trash", "Remove everything you added (Ctrl+R)")
        self.clear_button.clicked.connect(self.reset)
        self.save_button = button("Save PDF", "primary", "save", "Save the filled-in PDF (Ctrl+S)")
        self.save_button.clicked.connect(self.primary_action)
        self.inspector.actions.addWidget(self.clear_button)
        self.inspector.actions.addWidget(self.save_button, 1)

    # ----- opening -----
    def open_file(self):
        self.drop_zone.browse()

    def load(self, path):
        if self._busy:
            return
        if self._dirty and not self._confirm_discard():
            return
        try:
            document = self.processor.open(path)
        except PdfOpenError as error:
            self.inspector.banner.show_message("danger", f"Couldn’t open it: {os.path.basename(path)} {error}.")
            return
        self.document = document
        self.scene.clear()
        self.pages, self.fields, self._history, self._pending = [], [], [], None
        self._dirty = False
        y = 0.0
        widest = max(g.width for g in document.pages)
        for index, geometry in enumerate(document.pages):
            page = PageItem(index, geometry.width, geometry.height)
            page.setPos((widest - geometry.width) / 2, y)
            self.scene.addItem(page)
            self.pages.append(page)
            y += geometry.height + PAGE_GAP
        self.scene.setSceneRect(QRectF(-PAGE_GAP, -PAGE_GAP, widest + 2 * PAGE_GAP, y + PAGE_GAP))
        for info in document.fields:
            item_type = FieldTextItem if info.kind == "text" else FieldCheckItem
            self.fields.append(item_type(self, self.pages[info.page], info))
        self.fields.sort(key=lambda f: (f.info.page, round(f.info.rect[1] / 4), f.info.rect[0]))

        scale = 2.0 if len(document.pages) <= 20 else 1.25  # keep memory in check for long PDFs
        self._render_token += 1
        token = self._render_token
        self.jobs.start(render_pages, path, scale,
                        on_progress=lambda index, image, t=token: self._on_rendered(t, index, image, scale))
        self.inspector.banner.hide()
        self._fit = True
        self._refresh()
        self.fit_width()
        self.view.verticalScrollBar().setValue(self.view.verticalScrollBar().minimum())
        self.view.setFocus()

    def _on_rendered(self, token, index, image, scale):
        if token == self._render_token and index < len(self.pages):
            self.pages[index].set_image(image, scale)

    def _confirm_discard(self):
        answer = QMessageBox.question(
            self.window(), "Discard your changes?",
            "You have unsaved changes in this PDF. Open another one anyway?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        return answer == QMessageBox.StandardButton.Discard

    # ----- adding -----
    def current_tool(self):
        return TOOLS[self.tool_control.current()][1]

    def current_ink(self):
        return INK_CHOICES[self.ink_control.current()][1]

    def place(self, page, point):
        if self._busy:
            return
        tool, ink = self.current_tool(), self.current_ink()
        if tool == "sign":
            signature = self.ensure_signature()
            if signature is None:
                return
            width = min(SIGNATURE_WIDTH, page.rect().width() * 0.6)
            height = width / signature.aspect
            x, y = point.x() - width / 2, point.y() - height / 2
            if self.snap_control.current() == 0:
                line = snap_to_line(page.image, page.scale_factor, point.x(), point.y(), search_below=24)
                if line is not None:
                    y = line - height * 0.78  # signatures sit on the line, dipping slightly below it
            mark = Mark(page.index, "signature", x, y, ink=ink, width=width, signature=signature)
        elif tool in ("check", "cross"):
            size = max(10, self.text_size + 3)
            mark = Mark(page.index, tool, point.x() - size / 2, point.y() - size / 2, size=size, ink=ink)
        else:
            ascent, line_height = text_metrics(self.text_size)
            y = point.y() - line_height / 2
            if self.snap_control.current() == 0:
                line = snap_to_line(page.image, page.scale_factor, point.x(), point.y())
                if line is not None:
                    y = line - 2 - ascent  # baseline just above the line
            text = today_text() if tool == "date" else ""
            mark = Mark(page.index, "text", point.x(), y, text, self.text_size, ink)
        was_dirty = self._dirty
        self.begin_change()
        item = self._make_item(mark)
        self._commit_change()
        item.setSelected(True)
        if mark.kind == "text" and not mark.text:
            # An empty box only counts once something is typed: the edit finishing decides.
            item.start_editing()
            self._pending = self._history.pop() if self._history else None
            self._dirty = was_dirty
        self._refresh()

    def place_box(self, page, rect):
        """A dragged box: a text area that wraps at the box's width."""
        if self._busy:
            return
        width = max(MIN_BOX_WIDTH, min(rect.width(), page.rect().width() - rect.x()))
        mark = Mark(page.index, "text", rect.x(), rect.y(), "", self.text_size, self.current_ink(), width=width)
        was_dirty = self._dirty
        self._pending = None
        self.begin_change()  # the state before the box: what undo returns to once something is typed
        item = self._make_item(mark)
        item.setSelected(True)
        item.start_editing()  # an empty box disappears and leaves no undo step
        self._dirty = was_dirty
        self._refresh()

    def _make_item(self, mark):
        page = self.pages[mark.page]
        if mark.kind == "text":
            return TextMarkItem(self, page, mark)
        if mark.kind == "signature":
            return SignatureItem(self, page, mark)
        return SymbolMarkItem(self, page, mark)

    def marks(self):
        return [i for i in self.scene.items() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]

    # ----- signature -----
    def _settings(self):
        return QSettings(*SETTINGS)

    def _load_signature(self):
        text = self._settings().value(SIGNATURE_KEY, "")
        try:
            return Signature.from_json(text) if text else None
        except Exception:
            return None  # an unreadable saved signature: start fresh

    def ensure_signature(self):
        if self.signature is None:
            self.edit_signature()
        return self.signature

    def edit_signature(self):
        dialog = SignatureDialog(self.window())
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.signature is not None:
            self.signature = dialog.signature
            self._settings().setValue(SIGNATURE_KEY, self.signature.to_json())
            self.tool_control.set_current([k for _, k in TOOLS].index("sign"))
        self._refresh()

    def forget_signature(self):
        self.signature = None
        self._settings().remove(SIGNATURE_KEY)
        self.toast.show_toast("info", "Signature removed from this computer",
                              "Signatures already placed on this PDF stay until you remove them.")
        self._refresh()

    # ----- changes and undo -----
    def snapshot(self):
        marks = sorted((i.to_mark() for i in self.marks()), key=lambda m: (m.page, m.y, m.x))
        return marks, {f.info.name: f.value() for f in self.fields}

    def begin_change(self):
        if self._pending is None:
            self._pending = self.snapshot()

    def _commit_change(self):
        if self._pending is not None:
            self._history.append(self._pending)
            self._pending = None
            self._dirty = True

    def finish_text_edit(self, item, text_before):
        if not item.toPlainText().strip():
            self.scene.removeItem(item)  # an empty box disappears
            if not text_before.strip():
                self._pending = None  # nothing happened, as far as undo is concerned
            else:
                self._commit_change()
        elif item.toPlainText() != text_before:
            self._commit_change()
        else:
            self._pending = None
        self._refresh()

    def finish_resize(self, changed):
        if changed:
            self._commit_change()
        else:
            self._pending = None
        self._refresh()

    def finish_field_edit(self, changed):
        if changed:
            self._commit_change()
        else:
            self._pending = None
        self._refresh()

    def record_move(self, before):
        _, fields = self.snapshot()
        moved = {id(i): p for i, p in before.items()}
        restore = []
        for item in self.marks():
            mark = item.to_mark()
            if id(item) in moved:
                mark = replace(mark, x=moved[id(item)].x(), y=moved[id(item)].y())
            restore.append(mark)
        self._history.append((restore, fields))
        self._dirty = True
        self._refresh()

    def undo(self):
        focus = self.scene.focusItem()
        if focus is not None:
            focus.clearFocus()
        if not self._history:
            return
        marks, fields = self._history.pop()
        for item in self.marks():
            self.scene.removeItem(item)
        for mark in marks:
            self._make_item(mark)
        for field in self.fields:
            field.set_value(fields.get(field.info.name, field.info.value))
        self._dirty = bool(self._history)
        self._refresh()

    def delete_selected(self):
        selected = [i for i in self.scene.selectedItems() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]
        if not selected:
            return
        self.begin_change()
        for item in selected:
            self.scene.removeItem(item)
        self._commit_change()
        self._refresh()

    def nudge(self, dx, dy):
        selected = [i for i in self.scene.selectedItems() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]
        if not selected:
            return
        self.begin_change()
        for item in selected:
            item.setPos(item.pos() + QPointF(dx, dy))
        self._commit_change()

    def change_size(self, step):
        index = min(range(len(SIZES)), key=lambda i: abs(SIZES[i] - self.text_size))
        self.text_size = SIZES[max(0, min(len(SIZES) - 1, index + step))]
        selected = [i for i in self.scene.selectedItems() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]
        if selected:
            self.begin_change()
            for item in selected:
                if item.kind == "signature":
                    page_width = item.page.rect().width() - item.x()
                    item.set_width(min(page_width, max(30.0, item.width * (1.15 if step > 0 else 1 / 1.15))))
                else:
                    item.set_size(self.text_size if item.kind == "text" else max(10, self.text_size + 3))
            self._commit_change()
        self._refresh()

    def _ink_changed(self, *_):
        selected = [i for i in self.scene.selectedItems() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]
        if selected:
            self.begin_change()
            for item in selected:
                item.set_ink(self.current_ink())
            self._commit_change()
        self._refresh()

    def _selection_changed(self):
        selected = [i for i in self.scene.selectedItems() if isinstance(i, TextMarkItem)]
        if len(selected) == 1:
            self.text_size = selected[0].size
            ink_index = [k for _, k in INK_CHOICES].index(selected[0].ink)
            if self.ink_control.current() != ink_index:
                self.ink_control.blockSignals(True)
                self.ink_control.set_current(ink_index)
                self.ink_control.blockSignals(False)
        self._refresh()

    # ----- form fields -----
    def focus_next_field(self, current, step):
        if not self.fields:
            return
        index = self.fields.index(current) if current in self.fields else (-1 if step > 0 else 0)
        target = self.fields[(index + step) % len(self.fields)]
        target.setFocus(Qt.FocusReason.TabFocusReason)
        self.reveal(target)

    def reveal(self, item):
        self.view.ensureVisible(item, 40, 80)

    # ----- zoom -----
    def _screen_scale(self):
        screen = self.screen() or self.window().screen()
        return (screen.logicalDotsPerInch() if screen else 96) / 72

    def set_zoom(self, zoom):
        self.zoom = max(0.25, min(4.0, zoom))
        self.view.setTransform(QTransform.fromScale(self.zoom, self.zoom))
        self._refresh()

    def zoom_by(self, step):
        actual = self.zoom / self._screen_scale()
        if step > 0:
            target = next((z for z in ZOOM_STEPS if z > actual + 0.01), ZOOM_STEPS[-1])
        else:
            target = next((z for z in reversed(ZOOM_STEPS) if z < actual - 0.01), ZOOM_STEPS[0])
        self._fit = False
        self.set_zoom(target * self._screen_scale())

    def fit_width(self):
        if not self.pages:
            return
        self._fit = True
        widest = max(p.rect().width() for p in self.pages)
        available = self.view.viewport().width() - 32
        self.set_zoom(max(0.25, available / (widest + 2 * PAGE_GAP)) if available > 50 else 1.0)

    def view_resized(self):
        if self._fit and self.pages:
            self.fit_width()

    # ----- shortcuts -----
    def primary_action(self):
        if not self.document or self._busy:
            return
        focus = self.scene.focusItem()
        if focus is not None:
            focus.clearFocus()  # finish what's being typed
        stem = os.path.splitext(os.path.basename(self.document.path))[0]
        path, _ = QFileDialog.getSaveFileName(self.window(), "Save filled PDF",
                                              os.path.join(os.path.dirname(self.document.path), f"{stem}_filled.pdf"),
                                              "PDF document (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        marks, values = self.snapshot()
        self._busy = True
        self.inspector.banner.hide()
        self._refresh()
        self.jobs.start(self.processor.save, self.document, marks, values, path, on_done=self._on_saved)

    def _on_saved(self, result, error):
        self._busy = False
        if error or not result.success:
            self._refresh()
            self.inspector.banner.show_message("danger", f"Couldn’t save the PDF: {error or result.error}")
            return
        self._dirty = False
        parts = []
        if result.marks:
            parts.append(f"{result.marks} addition{'s' if result.marks > 1 else ''}")
        if result.fields:
            parts.append(f"{result.fields} field{'s' if result.fields > 1 else ''} filled")
        message = " · ".join(parts + [format_bytes(result.size)])
        self.inspector.banner.show_message("success", f"Saved: {message}. Text you typed is real, selectable text.")
        self.notify_saved(result.path, message, open_file=True)
        if os.path.normcase(os.path.abspath(result.path)) == os.path.normcase(os.path.abspath(self.document.path)):
            self.load(result.path)  # saved over the original: reopen so fields and pages match the file
        self._refresh()

    def reset(self):
        """Remove everything the user added (with Undo). Field values go back to the file's."""
        items = self.marks()
        changed_fields = [f for f in self.fields if f.value() != f.info.value]
        if not items and not changed_fields:
            return
        self.begin_change()
        for item in items:
            self.scene.removeItem(item)
        for field in changed_fields:
            field.set_value(field.info.value)
        self._commit_change()
        self.toast.show_toast("info", "Cleared what you added", "", "Undo", self.undo)
        self._refresh()

    # ----- state → UI -----
    def _refresh(self, *_):
        has_doc = self.document is not None
        self.workspace_stack.setCurrentWidget(self.viewer if has_doc else self.drop_zone)
        self.tool_hint.setText(TOOL_HINTS[self.current_tool()])
        self.size_label.setText(f"{self.text_size} pt")
        self.smaller.setEnabled(self.text_size > SIZES[0])
        self.bigger.setEnabled(self.text_size < SIZES[-1])
        selected = [i for i in self.scene.selectedItems() if isinstance(i, (TextMarkItem, SymbolMarkItem, SignatureItem))]
        self.style_hint.setText("Applies to the selected item." if selected else "Used for what you add next.")
        self.zoom_label.setText(f"{round(100 * self.zoom / self._screen_scale())}%")

        show_signature = self.current_tool() == "sign" or self.signature is not None
        self.signature_section.setVisible(show_signature)
        if show_signature:
            if self.signature is not None:
                self.signature_preview.setPixmap(signature_pixmap(self.signature, 240, 60, self.current_ink()))
                self.signature_caption.setText("Saved on this computer. Choose Sign above, then click the page.")
                self.signature_button.setText(" Change…")
            else:
                self.signature_preview.setText("No signature yet")
                self.signature_caption.setText("Draw it with your mouse or touchpad, or upload a photo of it.")
                self.signature_button.setText(" Add signature…")
            self.signature_preview.setVisible(self.signature is not None)
            self.forget_button.setVisible(self.signature is not None)

        fields = self.document.fields if has_doc else []
        self.fields_section.setVisible(bool(fields))
        if self.add_section.property("divider") != bool(fields):
            self.add_section.setProperty("divider", bool(fields))  # no line above the first visible section
            repolish(self.add_section)
        if fields:
            texts = sum(f.kind == "text" for f in fields)
            boxes = len(fields) - texts
            parts = [f"{texts} text field{'s' if texts != 1 else ''}"] if texts else []
            if boxes:
                parts.append(f"{boxes} checkbox{'es' if boxes != 1 else ''}")
            text = (f"This PDF is fillable: {' and '.join(parts)}, highlighted on the page. Click one to type, "
                    "and press Tab for the next.")
            if self.document.skipped_fields:
                text += f" {self.document.skipped_fields} other field{'s' if self.document.skipped_fields > 1 else ''} " \
                        "(lists or option buttons) can be filled in a PDF reader."
            self.fields_text.setText(text)

        has_changes = bool(self.marks()) or any(f.value() != f.info.value for f in self.fields)
        self.save_button.setText(" Saving…" if self._busy else " Save PDF")
        self.save_button.setEnabled(has_doc and not self._busy)
        self.clear_button.setEnabled(has_changes and not self._busy)
        self.undo_button.setEnabled(bool(self._history) and not self._busy)
        for widget in (self.open_button, self.view, self.tool_control, self.snap_control, self.ink_control):
            widget.setEnabled(not self._busy)
