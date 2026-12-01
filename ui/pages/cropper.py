"""Image Cropper page (DESIGN.md §8.3) and its interactive crop canvas (§7.7)."""

import os

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QSlider, QSpinBox, QWidget

from apps.image_cropper.cropper_logic import ImageCropperProcessor
from ui.components import (
    DropSurface, DropZone, ImageWell, SegmentedControl, ToolPage, button, describe_image,
    draw_checker, fit_rect, label,
)
from ui.theme import color

RATIOS = [("Free", None), ("1:1", 1.0), ("4:3", 4 / 3), ("3:2", 3 / 2), ("16:9", 16 / 9), ("Custom", "custom")]
SAVE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WebP": ".webp"}


class CropCanvas(DropSurface):
    """Image surface with a crop selection kept in image pixels.

    Drag a handle or edge to resize, inside to move, elsewhere to draw a new selection.
    Double-click selects everything again.
    """

    crop_changed = Signal(QPixmap)
    INSET = 16
    HANDLE = 10
    GRAB = 10      # px around handles/edges that still counts as grabbing them
    MIN_SIZE = 4   # image px; smaller drags are treated as clicks
    FILL_THRESHOLD = 0.85  # selection/image area at which dragging inside draws instead of moving

    def __init__(self, processor, parent=None):
        super().__init__(parent)
        self.processor = processor
        self.setMinimumSize(320, 300)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.original_pixmap = QPixmap()
        self.pixmap = QPixmap()
        self.selection = QRect()
        self.aspect_ratio = None
        self.zoom = 1.0
        self._gesture = None  # current drag: (draw, anchor) | (move, start, rect) | (edge, side, rect)
        self._before = QRect()

    # ----- image state -----
    def load_image(self, path):
        loaded = self.processor.load_image(path)
        if loaded is None:
            return False
        self.original_pixmap = self.pixmap = loaded
        self.zoom = 1.0
        self.set_aspect_ratio(self.aspect_ratio)
        return True

    def reset_image(self):
        self.pixmap = self.original_pixmap
        self.zoom = 1.0
        self.set_aspect_ratio(self.aspect_ratio)

    def clear_image(self):
        self.original_pixmap = self.pixmap = QPixmap()
        self.selection = QRect()
        self.update()

    def set_zoom(self, percent):
        self.zoom = percent / 100
        self.update()

    def rotate(self, degrees):
        if self.pixmap.isNull():
            return
        self.pixmap = self.processor.rotate(self.pixmap, degrees)
        self.set_aspect_ratio(self.aspect_ratio)

    def set_aspect_ratio(self, ratio):
        """Select the largest centered area with this ratio (whole image for freeform)."""
        self.aspect_ratio = ratio
        if self.pixmap.isNull():
            return
        w, h = self.pixmap.width(), self.pixmap.height()
        if ratio:
            h = min(h, round(w / ratio))
            w = min(w, round(h * ratio))
        self.selection = QRect((self.pixmap.width() - w) // 2, (self.pixmap.height() - h) // 2, w, h)
        self.update()
        self.emit_crop()

    def cropped_pixmap(self):
        return self.processor.crop(self.pixmap, self.selection)

    def emit_crop(self):
        crop = self.cropped_pixmap()
        if not crop.isNull():
            self.crop_changed.emit(crop)

    # ----- geometry -----
    def image_rect(self):
        bounds = QRectF(self.rect()).adjusted(self.INSET, self.INSET, -self.INSET, -self.INSET)
        return fit_rect(self.pixmap.size(), bounds, self.zoom)

    def to_image(self, point):
        rect = self.image_rect()
        x = round((point.x() - rect.x()) * self.pixmap.width() / rect.width())
        y = round((point.y() - rect.y()) * self.pixmap.height() / rect.height())
        return QPoint(max(0, min(x, self.pixmap.width())), max(0, min(y, self.pixmap.height())))

    def to_widget(self, rect):
        image = self.image_rect()
        sx, sy = image.width() / self.pixmap.width(), image.height() / self.pixmap.height()
        return QRectF(image.x() + rect.x() * sx, image.y() + rect.y() * sy, rect.width() * sx, rect.height() * sy)

    # ----- mouse -----
    # One gesture per press, decided by where you press:
    #   on a handle/edge -> resize, inside -> move, anywhere else -> draw a new selection.
    # When the selection covers most of the image (nothing useful to move), pressing inside draws instead.

    CURSORS = {
        "draw": Qt.CursorShape.CrossCursor, "move": Qt.CursorShape.SizeAllCursor,
        "l": Qt.CursorShape.SizeHorCursor, "r": Qt.CursorShape.SizeHorCursor,
        "t": Qt.CursorShape.SizeVerCursor, "b": Qt.CursorShape.SizeVerCursor,
        "tl": Qt.CursorShape.SizeFDiagCursor, "br": Qt.CursorShape.SizeFDiagCursor,
        "tr": Qt.CursorShape.SizeBDiagCursor, "bl": Qt.CursorShape.SizeBDiagCursor,
    }

    def _hit(self, point):
        if self.selection.isEmpty():
            return "draw"
        sel = self.to_widget(self.selection)
        grab = self.GRAB
        x, y = point.x(), point.y()
        in_x_span = sel.left() - grab <= x <= sel.right() + grab
        in_y_span = sel.top() - grab <= y <= sel.bottom() + grab
        vertical = ""
        if in_x_span:
            if abs(y - sel.top()) <= grab:
                vertical = "t"
            elif abs(y - sel.bottom()) <= grab:
                vertical = "b"
        horizontal = ""
        if in_y_span:
            if abs(x - sel.left()) <= grab:
                horizontal = "l"
            elif abs(x - sel.right()) <= grab:
                horizontal = "r"
        if vertical or horizontal:
            return vertical + horizontal
        if sel.contains(point):
            return "draw" if self._fills_image() else "move"
        return "draw"

    def _fills_image(self):
        """A selection covering most of the image has nowhere useful to move, so drags inside it draw."""
        image_area = self.pixmap.width() * self.pixmap.height()
        return self.selection.width() * self.selection.height() >= self.FILL_THRESHOLD * image_area

    def _ratio_rect(self, anchor, end):
        """Rect from a fixed anchor toward end, kept inside the image and at the locked ratio."""
        width, height = self.pixmap.width(), self.pixmap.height()
        dx, dy = end.x() - anchor.x(), end.y() - anchor.y()
        sx, sy = (1 if dx >= 0 else -1), (1 if dy >= 0 else -1)
        w, h = abs(dx), abs(dy)
        max_w = width - anchor.x() if sx > 0 else anchor.x()
        max_h = height - anchor.y() if sy > 0 else anchor.y()
        if self.aspect_ratio:
            ratio = self.aspect_ratio
            if w / ratio > h:
                h = w / ratio
            else:
                w = h * ratio
            if w > max_w:
                w, h = max_w, max_w / ratio
            if h > max_h:
                w, h = max_h * ratio, max_h
        w, h = round(min(w, max_w)), round(min(h, max_h))
        x = anchor.x() if sx > 0 else anchor.x() - w
        y = anchor.y() if sy > 0 else anchor.y() - h
        return QRect(x, y, w, h)

    def _resize_edge(self, edge, original, point):
        """Drag a single edge; with a locked ratio the other side grows around the center."""
        left, top = original.x(), original.y()
        right, bottom = left + original.width(), top + original.height()
        if not self.aspect_ratio:
            if edge == "l":
                left = point.x()
            elif edge == "r":
                right = point.x()
            elif edge == "t":
                top = point.y()
            else:
                bottom = point.y()
            return QRect(min(left, right), min(top, bottom), abs(right - left), abs(bottom - top))

        width, height, ratio = self.pixmap.width(), self.pixmap.height(), self.aspect_ratio
        if edge in ("l", "r"):
            anchor_x = right if edge == "l" else left
            toward_left = point.x() < anchor_x
            w = min(abs(point.x() - anchor_x), anchor_x if toward_left else width - anchor_x)
            h = min(w / ratio, height)
            w = h * ratio
            y = max(0, min((top + bottom) / 2 - h / 2, height - h))
            x = anchor_x - w if toward_left else anchor_x
            return QRect(round(x), round(y), round(w), round(h))
        anchor_y = bottom if edge == "t" else top
        toward_top = point.y() < anchor_y
        h = min(abs(point.y() - anchor_y), anchor_y if toward_top else height - anchor_y)
        w = min(h * ratio, width)
        h = w / ratio
        x = max(0, min((left + right) / 2 - w / 2, width - w))
        y = anchor_y - h if toward_top else anchor_y
        return QRect(round(x), round(y), round(w), round(h))

    def mousePressEvent(self, event):
        if self.pixmap.isNull() or event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position()
        image_point = self.to_image(point.toPoint())
        kind = self._hit(point)
        self._before = QRect(self.selection)
        if kind == "draw":
            self._gesture = ("draw", image_point)
            self.selection = QRect(image_point, image_point)
        elif kind == "move":
            self._gesture = ("move", image_point, QRect(self.selection))
        elif len(kind) == 2:
            # Corner: the opposite corner stays put, exactly like drawing from it.
            sel = self.selection
            left, top = sel.x(), sel.y()
            right, bottom = left + sel.width(), top + sel.height()
            anchor = {"tl": QPoint(right, bottom), "tr": QPoint(left, bottom),
                      "bl": QPoint(right, top), "br": QPoint(left, top)}[kind]
            self._gesture = ("draw", anchor)
        else:
            self._gesture = ("edge", kind, QRect(self.selection))
        self.setCursor(self.CURSORS[kind])
        self.update()

    def mouseMoveEvent(self, event):
        if self.pixmap.isNull():
            return
        point = event.position()
        if self._gesture is None:
            self.setCursor(self.CURSORS[self._hit(point)])
            return
        image_point = self.to_image(point.toPoint())
        kind = self._gesture[0]
        if kind == "draw":
            self.selection = self._ratio_rect(self._gesture[1], image_point)
        elif kind == "move":
            _, start, original = self._gesture
            moved = original.translated(image_point - start)
            moved.moveLeft(max(0, min(moved.left(), self.pixmap.width() - moved.width())))
            moved.moveTop(max(0, min(moved.top(), self.pixmap.height() - moved.height())))
            self.selection = moved
        else:
            _, edge, original = self._gesture
            self.selection = self._resize_edge(edge, original, image_point)
        self.update()
        self.emit_crop()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self._gesture is None:
            return
        if self.selection.width() < self.MIN_SIZE or self.selection.height() < self.MIN_SIZE:
            self.selection = self._before  # a click or a tiny drag: keep what you had
        self._gesture = None
        self.setCursor(self.CURSORS[self._hit(event.position())])
        self.update()
        self.emit_crop()

    def mouseDoubleClickEvent(self, event):
        """Double-click selects the whole image (or the largest area at the locked ratio)."""
        if not self.pixmap.isNull() and event.button() == Qt.MouseButton.LeftButton:
            self._gesture = None
            self.set_aspect_ratio(self.aspect_ratio)

    # ----- painting -----
    def paintEvent(self, event):
        painter = QPainter(self)
        self.paint_well(painter)
        painter.setClipPath(self.well_path())
        if self.pixmap.isNull():
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        image = self.image_rect()
        draw_checker(painter, image.toAlignedRect())
        painter.drawPixmap(image, self.pixmap, QRectF(self.pixmap.rect()))
        if not self.selection.isEmpty():
            self._paint_selection(painter, image)
        corner = QPointF(self.width() - 12, self.height() - 12)
        self._paint_pill(painter, f"{round(self.zoom * 100)}%", corner, anchor="br")
        self.paint_drag_border(painter)

    def _paint_selection(self, painter, image):
        sel = self.to_widget(self.selection)
        scrim = QPainterPath()
        scrim.addRect(image)
        hole = QPainterPath()
        hole.addRect(sel)
        painter.fillPath(scrim.subtracted(hole), color("overlay.scrim"))

        dragging = self._gesture is not None
        if dragging:
            painter.setPen(QPen(color("overlay.guide"), 1))
            for i in (1, 2):
                x = sel.left() + sel.width() * i / 3
                y = sel.top() + sel.height() * i / 3
                painter.drawLine(QPointF(x, sel.top()), QPointF(x, sel.bottom()))
                painter.drawLine(QPointF(sel.left(), y), QPointF(sel.right(), y))

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(color("overlay.outline"), 3))
        painter.drawRect(sel)
        painter.setPen(QPen(color("bg.surface"), 1.5))
        painter.drawRect(sel)

        painter.setPen(QPen(color("accent"), 1.5))
        painter.setBrush(color("bg.surface"))
        half = self.HANDLE / 2
        cx, cy = sel.center().x(), sel.center().y()
        for x, y in ((sel.left(), sel.top()), (cx, sel.top()), (sel.right(), sel.top()),
                     (sel.left(), cy), (sel.right(), cy),
                     (sel.left(), sel.bottom()), (cx, sel.bottom()), (sel.right(), sel.bottom())):
            painter.drawRoundedRect(QRectF(x - half, y - half, self.HANDLE, self.HANDLE), 2, 2)

        if dragging:
            text = f"{self.selection.width()} × {self.selection.height()}"
            self._paint_pill(painter, text, QPointF(sel.left(), sel.top() - 8), anchor="bl")

    def _paint_pill(self, painter, text, point, anchor):
        metrics = painter.fontMetrics()
        w, h = metrics.horizontalAdvance(text) + 16, metrics.height() + 8
        x = point.x() - w if anchor == "br" else point.x()
        y = max(4, point.y() - h)
        rect = QRectF(x, y, w, h)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color("overlay.pill"))
        painter.drawRoundedRect(rect, 6, 6)
        painter.setPen(color("checker.a"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


class CropperPage(ToolPage):
    name = "Image Cropper"
    subtitle = "Drag to select an area, pull the edges or corners to adjust it, then save. Double-click to select everything."
    description = "Crop to any ratio, rotate and preview before saving as PNG, JPG or WebP."
    icon_name = "crop"
    illustration = "imageCrop.png"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.processor = ImageCropperProcessor()
        self.current_path = None

        self.drop_zone = DropZone()
        self.drop_zone.file_selected.connect(self.load_image)
        self.canvas = CropCanvas(self.processor)
        self.canvas.file_dropped.connect(self.load_image)
        self.canvas.crop_changed.connect(self._update_preview)
        self.workspace_stack.addWidget(self.drop_zone)
        self.workspace_stack.addWidget(self.canvas)

        # Source
        source = self.inspector.add_section("Source")
        self.file_name = label("No image selected yet", "body")
        self.file_meta = label("", "caption")
        self.file_meta.hide()
        source.body.addWidget(self.file_name)
        source.body.addWidget(self.file_meta)
        source_row = QHBoxLayout()
        source_row.setSpacing(8)
        self.open_button = button("Open image…", "secondary", "image", "Open an image (Ctrl+O)")
        self.open_button.clicked.connect(self.open_file)
        source_row.addWidget(self.open_button, 1)
        self.close_button = button("", "icon", "close", "Close image and start over")
        self.close_button.clicked.connect(self.start_over)
        self.close_button.hide()
        source_row.addWidget(self.close_button)
        source.body.addLayout(source_row)

        # Crop ratio
        ratio = self.inspector.add_section("Crop ratio")
        self.ratio_control = SegmentedControl([name for name, _ in RATIOS], columns=3)
        self.ratio_control.changed.connect(self._apply_ratio)
        ratio.body.addWidget(self.ratio_control)
        self.custom_row = QWidget()
        custom = QHBoxLayout(self.custom_row)
        custom.setContentsMargins(0, 0, 0, 0)
        custom.setSpacing(8)
        self.custom_w, self.custom_h = QSpinBox(), QSpinBox()
        for spin, prefix in ((self.custom_w, "W  "), (self.custom_h, "H  ")):
            spin.setRange(1, 999)
            spin.setValue(1)
            spin.setPrefix(prefix)
            spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
            spin.valueChanged.connect(self._apply_ratio)
            custom.addWidget(spin)
        self.custom_row.hide()
        ratio.body.addWidget(self.custom_row)

        # Transform
        transform = self.inspector.add_section("Transform")
        rotate_row = QHBoxLayout()
        rotate_row.setSpacing(8)
        left = button("Rotate left", "secondary", "rotate-ccw", "Rotate 90° counter-clockwise")
        right = button("Rotate right", "secondary", "rotate-cw", "Rotate 90° clockwise")
        left.clicked.connect(lambda: self.canvas.rotate(-90))
        right.clicked.connect(lambda: self.canvas.rotate(90))
        rotate_row.addWidget(left)
        rotate_row.addWidget(right)
        transform.body.addLayout(rotate_row)
        zoom_row = QHBoxLayout()
        zoom_row.addWidget(label("Zoom", "label"))
        zoom_row.addStretch(1)
        self.zoom_value = label("100%", "caption")
        zoom_row.addWidget(self.zoom_value)
        transform.body.addLayout(zoom_row)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self._zoom)
        transform.body.addWidget(self.zoom_slider)
        self.transform_controls = [left, right, self.zoom_slider]

        # Preview
        preview = self.inspector.add_section("Preview")
        self.preview = ImageWell("Nothing to preview", inset=8)
        self.preview.setAcceptDrops(False)
        self.preview.setFixedHeight(140)
        preview.body.addWidget(self.preview)
        self.preview_meta = label("", "caption")
        preview.body.addWidget(self.preview_meta)

        # Footer
        self.reset_button = button("Reset", "ghost", "undo", "Reset crop, rotation and zoom (Ctrl+R)")
        self.reset_button.clicked.connect(self.reset)
        self.save_button = button("Save…", "primary", "save", "Save cropped image (Ctrl+S)")
        self.save_button.clicked.connect(self.primary_action)
        self.inspector.actions.addWidget(self.reset_button)
        self.inspector.actions.addWidget(self.save_button, 1)
        self._set_loaded(False)

    # ----- actions -----
    def open_file(self):
        self.drop_zone.browse()

    def load_image(self, path):
        if not self.canvas.load_image(path):
            self.inspector.banner.show_message("danger", "Couldn't open this file. Try a PNG, JPG or WebP image.")
            return
        self.current_path = path
        self.zoom_slider.setValue(100)
        self.workspace_stack.setCurrentWidget(self.canvas)
        self.file_name.setText(os.path.basename(path))
        self.file_meta.setText(describe_image(path, self.canvas.original_pixmap))
        self.inspector.banner.hide()
        self._set_loaded(True)

    def reset(self):
        if self.current_path:
            self.zoom_slider.setValue(100)
            self.canvas.reset_image()

    def start_over(self):
        self.current_path = None
        self.canvas.clear_image()
        self.preview.clear()
        self.preview_meta.setText("")
        self.workspace_stack.setCurrentWidget(self.drop_zone)
        self.file_name.setText("No image selected yet")
        self.inspector.banner.hide()
        self._set_loaded(False)

    def primary_action(self):
        crop = self.canvas.cropped_pixmap()
        if crop.isNull():
            return
        base = os.path.splitext(os.path.basename(self.current_path))[0]
        suggested = os.path.join(os.path.dirname(self.current_path), f"{base}_cropped.png")
        filters = ";;".join(f"{name} image (*{ext})" for name, ext in SAVE_FORMATS.items())
        path, chosen = QFileDialog.getSaveFileName(self.window(), "Save cropped image", suggested, filters)
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += next((ext for name, ext in SAVE_FORMATS.items() if chosen.startswith(name)), ".png")
        if self.processor.save(crop, path):
            self.inspector.banner.hide()
            self.notify_saved(path, f"{crop.width()} × {crop.height()} px")
        else:
            self.inspector.banner.show_message("danger", "Couldn't save the image. Check the folder and file type.")

    # ----- helpers -----
    def _set_loaded(self, loaded):
        self.file_meta.setVisible(loaded)
        self.close_button.setVisible(loaded)
        self.open_button.setText(" Replace image…" if loaded else " Open image…")
        for widget in (*self.transform_controls, self.reset_button, self.save_button):
            widget.setEnabled(loaded)

    def _apply_ratio(self, *_):
        _, ratio = RATIOS[self.ratio_control.current()]
        self.custom_row.setVisible(ratio == "custom")
        if ratio == "custom":
            ratio = self.custom_w.value() / self.custom_h.value()
        self.canvas.set_aspect_ratio(ratio)

    def _zoom(self, value):
        self.zoom_value.setText(f"{value}%")
        self.canvas.set_zoom(value)

    def _update_preview(self, pixmap):
        self.preview.set_pixmap(pixmap)
        self.preview_meta.setText(f"Output: {pixmap.width()} × {pixmap.height()} px")
