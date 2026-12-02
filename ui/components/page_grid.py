"""Reorderable grid of page cards (Images → PDF). See DESIGN.md §7.12."""

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QAbstractItemView, QListView, QListWidget, QListWidgetItem, QStyle, QStyledItemDelegate

from ui.theme import color, repolish

from .surfaces import fit_rect

MIN_CARD_W, CARD_H = 164, 218
THUMB_H = 150
ID_ROLE = Qt.ItemDataRole.UserRole


class PageCardDelegate(QStyledItemDelegate):
    """Paints one page: thumbnail, page-number badge, file name and size line.

    `lookup(page_id)` returns an object with .thumb (QPixmap or None), .name, .detail
    and .pending (bool), and optionally .pending_label (default "Compressing…").
    """

    def __init__(self, lookup, parent=None):
        super().__init__(parent)
        self.lookup = lookup
        self.card_width = MIN_CARD_W

    def sizeHint(self, option, index):
        return QSize(self.card_width, CARD_H)

    def paint(self, painter, option, index):
        entry = self.lookup(index.data(ID_ROLE))
        if entry is None:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)

        card = QRectF(option.rect).adjusted(6, 6, -6, -6)
        painter.setBrush(color("accent.subtle" if selected else "bg.surface"))
        if selected:
            painter.setPen(QPen(color("accent"), 2))
        else:
            painter.setPen(QPen(color("accent.border" if hovered else "border.subtle"), 1))
        painter.drawRoundedRect(card.adjusted(0.5, 0.5, -0.5, -0.5), 10, 10)

        thumb_area = QRectF(card.x() + 8, card.y() + 8, card.width() - 16, THUMB_H - 16)
        well = QPainterPath()
        well.addRoundedRect(thumb_area, 6, 6)
        painter.fillPath(well, color("bg.sunken"))
        base = QFont(option.font)
        if entry.thumb is not None and not entry.thumb.isNull():
            painter.drawPixmap(fit_rect(entry.thumb.size(), thumb_area.adjusted(4, 4, -4, -4)).toAlignedRect(), entry.thumb)
        if entry.pending:
            painter.setPen(color("text.muted"))
            font = QFont(base)
            font.setPointSizeF(8.5)
            painter.setFont(font)
            pill = QRectF(thumb_area.center().x() - 48, thumb_area.bottom() - 30, 96, 22)
            if entry.thumb is not None:
                painter.setBrush(color("bg.surface"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(pill, 6, 6)
                painter.setPen(color("text.secondary"))
                painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, "Updating…")
            else:
                painter.drawText(thumb_area, Qt.AlignmentFlag.AlignCenter,
                                 getattr(entry, "pending_label", "Compressing…"))

        # page number badge
        number = str(index.row() + 1)
        font = QFont(base)
        font.setPointSizeF(8.5)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        width = max(22, painter.fontMetrics().horizontalAdvance(number) + 12)
        badge = QRectF(thumb_area.x() + 6, thumb_area.y() + 6, width, 20)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color("accent") if selected else color("overlay.pill"))
        painter.drawRoundedRect(badge, 6, 6)
        painter.setPen(color("checker.a"))
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, number)

        # name + detail
        text_x, text_w = card.x() + 10, card.width() - 20
        font = QFont(base)
        font.setPointSizeF(9)
        font.setWeight(QFont.Weight.Medium)
        painter.setFont(font)
        painter.setPen(color("text.primary"))
        name = painter.fontMetrics().elidedText(entry.name, Qt.TextElideMode.ElideMiddle, int(text_w))
        painter.drawText(QRectF(text_x, card.y() + THUMB_H - 2, text_w, 20), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
        font = QFont(base)
        font.setPointSizeF(8.5)
        painter.setFont(font)
        painter.setPen(color("text.muted"))
        detail = painter.fontMetrics().elidedText(entry.detail, Qt.TextElideMode.ElideRight, int(text_w))
        painter.drawText(QRectF(text_x, card.y() + THUMB_H + 18, text_w, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, detail)
        painter.restore()


class PageGrid(QListWidget):
    """Wrapping grid whose order is the page order. Drag to reorder; drop files to add more."""

    files_dropped = Signal(list)
    delete_pressed = Signal()
    order_changed = Signal()

    def __init__(self, lookup, parent=None):
        super().__init__(parent)
        self.setObjectName("PageGrid")
        self.setViewMode(QListView.ViewMode.ListMode)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setWrapping(True)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDropIndicatorShown(True)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.delegate = PageCardDelegate(lookup, self)
        self.setItemDelegate(self.delegate)
        self.model().rowsMoved.connect(lambda *_: self._renumber())

    # ----- order -----
    def page_ids(self):
        return [self.item(row).data(ID_ROLE) for row in range(self.count())]

    def selected_ids(self):
        rows = sorted(self.row(item) for item in self.selectedItems())
        return [self.item(row).data(ID_ROLE) for row in rows]

    def add_page(self, page_id, row=None):
        item = QListWidgetItem()
        item.setData(ID_ROLE, page_id)
        item.setSizeHint(QSize(self.delegate.card_width, CARD_H))
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsDragEnabled)
        if row is None:
            self.addItem(item)
        else:
            self.insertItem(row, item)

    def set_order(self, ids, select=()):
        """Rebuild in the given order, keeping (or setting) the selection."""
        select = set(select)
        self.clear()
        for page_id in ids:
            self.add_page(page_id)
        for row in range(self.count()):
            if self.item(row).data(ID_ROLE) in select:
                self.item(row).setSelected(True)
        self._renumber()

    def move_selected(self, delta):
        """Shift selected pages one step earlier (-1) or later (+1); bounded by the ends."""
        ids, chosen = self.page_ids(), set(self.selected_ids())
        if not chosen:
            return
        order = range(len(ids)) if delta < 0 else range(len(ids) - 1, -1, -1)
        for i in order:
            j = i + delta
            if ids[i] in chosen and 0 <= j < len(ids) and ids[j] not in chosen:
                ids[i], ids[j] = ids[j], ids[i]
        self.set_order(ids, chosen)

    def move_selected_to(self, edge):
        """'start' or 'end': move the selection there, keeping its internal order."""
        ids, chosen = self.page_ids(), self.selected_ids()
        rest = [i for i in ids if i not in set(chosen)]
        self.set_order(chosen + rest if edge == "start" else rest + chosen, chosen)

    def refresh(self):
        self.viewport().update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_columns()

    def _fit_columns(self):
        """Stretch cards so each row is filled instead of leaving a gap on the right."""
        available = self.viewport().width() - 16  # Qt wraps a little before the viewport edge
        columns = max(1, available // MIN_CARD_W)
        width = max(MIN_CARD_W, available // columns)
        if width == self.delegate.card_width:
            return
        self.delegate.card_width = width
        for row in range(self.count()):
            self.item(row).setSizeHint(QSize(width, CARD_H))
        self.doItemsLayout()

    def _renumber(self):
        self.viewport().update()
        self.order_changed.emit()

    # ----- input -----
    def keyPressEvent(self, event):
        ctrl = event.modifiers() & Qt.KeyboardModifier.ControlModifier
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.delete_pressed.emit()
        elif ctrl and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Up):
            self.move_selected(-1)
        elif ctrl and event.key() in (Qt.Key.Key_Right, Qt.Key.Key_Down):
            self.move_selected(1)
        else:
            super().keyPressEvent(event)

    def _is_external(self, event):
        return event.source() is not self and event.mimeData().hasUrls()

    def _set_drag(self, active):
        self.setProperty("state", "drag" if active else "")
        repolish(self)

    def dragEnterEvent(self, event):
        if self._is_external(event):
            self._set_drag(True)
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if self._is_external(event):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        self._set_drag(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._set_drag(False)
        if self._is_external(event):
            paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
            if paths:
                self.files_dropped.emit(paths)
            event.acceptProposedAction()
            return
        super().dropEvent(event)
        self._renumber()
