"""Image Compressor page (DESIGN.md §8.2)."""

import os

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QSpinBox, QWidget

from apps.image_compressor.compressor_logic import HEIF_SUPPORTED, ImageProcessor
from ui.components import (
    DropZone, ImageWell, ResultStats, ToolPage, button, describe_image, format_bytes, label,
)

PRESETS_KB = (100, 250, 500, 1024)
FORMATS_LABEL = "PNG, JPG, JPEG, WebP" + (", HEIC" if HEIF_SUPPORTED else "")
FORMATS_TEXT = "PNG, JPG, WebP" + (" or HEIC" if HEIF_SUPPORTED else "")


def load_preview(processor, path):
    """Pixmap for the preview. Qt can't decode HEIC, so fall back to Pillow (which can, with pillow-heif)."""
    if not processor.is_valid(path):
        return QPixmap()
    pixmap = QPixmap(path)
    if not pixmap.isNull():
        return pixmap
    try:
        img = processor.load(path)
    except Exception:
        return QPixmap()
    image = QImage(img.tobytes(), img.width, img.height, img.width * 3, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(image.copy())  # copy: the bytes buffer is temporary


class _Signals(QObject):
    finished = Signal(object, str)


class _CompressJob(QRunnable):
    """Runs compression off the UI thread (DESIGN.md §9)."""

    def __init__(self, processor, source, target, target_kb):
        super().__init__()
        self.processor, self.source, self.target, self.target_kb = processor, source, target, target_kb
        self.signals = _Signals()

    def run(self):
        result = self.processor.compress_to_size(self.source, self.target, self.target_kb)
        self.signals.finished.emit(result, self.target)


class CompressorPage(ToolPage):
    name = "Image Compressor"
    subtitle = "Shrink an image to a target file size while keeping it looking good."
    description = "Hit an exact file size in KB. Great for uploads with size limits."
    icon_name = "compress"
    illustration = "compression.png"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.processor = ImageProcessor()
        self.current_path = None
        self._busy = False

        # Workspace: drop zone (empty) ↔ preview (loaded)
        file_filter = "Images (" + " ".join(f"*{ext}" for ext in self.processor.supported_formats) + ")"
        self.drop_zone = DropZone(file_filter=file_filter, formats_label=FORMATS_LABEL)
        self.drop_zone.file_selected.connect(self.load_image)
        self.preview = ImageWell()
        self.preview.file_dropped.connect(self.load_image)
        self.workspace_stack.addWidget(self.drop_zone)
        self.workspace_stack.addWidget(self.preview)

        # Source
        source = self.inspector.add_section("Source")
        self.file_name = label("No image selected yet", "body")
        self.file_meta = label("", "caption")
        self.file_meta.hide()
        source.body.addWidget(self.file_name)
        source.body.addWidget(self.file_meta)
        self.open_button = button("Open image…", "secondary", "image", "Open an image (Ctrl+O)")
        self.open_button.clicked.connect(self.open_file)
        source.body.addWidget(self.open_button)

        # Target size
        target = self.inspector.add_section("Target size")
        self.target_input = QSpinBox()
        self.target_input.setRange(1, 99999)
        self.target_input.setValue(500)
        self.target_input.setSuffix(" KB")
        self.target_input.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.target_input.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.target_input.valueChanged.connect(self._sync_presets)
        target.body.addWidget(self.target_input)
        presets = QWidget()
        preset_row = QHBoxLayout(presets)
        preset_row.setContentsMargins(0, 0, 0, 0)
        preset_row.setSpacing(6)
        self.preset_buttons = {}
        for kb in PRESETS_KB:
            chip = button(format_bytes(kb * 1024), "chip")
            chip.setCheckable(True)
            chip.clicked.connect(lambda _=False, value=kb: self.target_input.setValue(value))
            preset_row.addWidget(chip)
            self.preset_buttons[kb] = chip
        preset_row.addStretch(1)
        target.body.addWidget(presets)
        self._sync_presets(self.target_input.value())

        # Output
        output = self.inspector.add_section("Output")
        output.body.addWidget(label(
            "Saved as JPG for the best compression. Transparent areas become white.",
            "caption", word_wrap=True,
        ))

        # Result (shown after a run)
        self.result_section = self.inspector.add_section("Result")
        self.stats = ResultStats()
        self.result_section.body.addWidget(self.stats)
        self.result_section.hide()

        # Footer
        self.compress_button = button("Compress && save…", "primary", "save", "Compress and save (Ctrl+S)")
        self.compress_button.setEnabled(False)
        self.compress_button.clicked.connect(self.primary_action)
        self.inspector.actions.addWidget(self.compress_button, 1)

    # ----- actions -----
    def open_file(self):
        self.drop_zone.browse()

    def load_image(self, path):
        if self._busy:
            return
        pixmap = load_preview(self.processor, path)
        if pixmap.isNull():
            self.inspector.banner.show_message(
                "danger", f"Couldn't open this file. Try a {FORMATS_TEXT} image.")
            return
        self.current_path = path
        self.preview.set_pixmap(pixmap)
        self.workspace_stack.setCurrentWidget(self.preview)
        self.file_name.setText(os.path.basename(path))
        self.file_meta.setText(describe_image(path, pixmap))
        self.file_meta.show()
        self.open_button.setText(" Replace image…")
        self.compress_button.setEnabled(True)
        self.result_section.hide()
        self.inspector.banner.hide()

    def primary_action(self):
        if not self.current_path or self._busy:
            return
        name = os.path.splitext(os.path.basename(self.current_path))[0]
        suggested = os.path.join(os.path.dirname(self.current_path), f"{name}_compressed.jpg")
        save_path, _ = QFileDialog.getSaveFileName(self.window(), "Save compressed image", suggested, "JPEG image (*.jpg)")
        if not save_path:
            return
        if not save_path.lower().endswith((".jpg", ".jpeg")):
            save_path += ".jpg"
        self._set_busy(True)
        job = _CompressJob(self.processor, self.current_path, save_path, self.target_input.value())
        job.signals.finished.connect(self._on_finished)
        self._job = job  # keep signals alive until finished
        QThreadPool.globalInstance().start(job)

    def reset(self):
        if self._busy:
            return
        self.current_path = None
        self.preview.clear()
        self.workspace_stack.setCurrentWidget(self.drop_zone)
        self.file_name.setText("No image selected yet")
        self.file_meta.hide()
        self.open_button.setText(" Open image…")
        self.compress_button.setEnabled(False)
        self.result_section.hide()
        self.inspector.banner.hide()

    # ----- helpers -----
    def _set_busy(self, busy):
        self._busy = busy
        self.compress_button.setText(" Compressing…" if busy else " Compress && save…")
        for widget in (self.compress_button, self.open_button, self.target_input, *self.preset_buttons.values()):
            widget.setEnabled(not busy)
        self.preview.setAcceptDrops(not busy)

    def _on_finished(self, result, save_path):
        self._set_busy(False)
        self._job = None
        if not result.success:
            self.result_section.hide()
            self.inspector.banner.show_message("danger", f"Compression failed: {result.error}")
            return
        self.stats.set_values(result.original_bytes, result.final_bytes)
        self.result_section.show()
        QTimer.singleShot(0, lambda: self.inspector.reveal(self.result_section))
        if result.reached:
            self.inspector.banner.show_message(
                "success", f"Compressed to {format_bytes(result.final_bytes)} (quality {result.quality}).")
        else:
            self.inspector.banner.show_message(
                "warning",
                f"Couldn't reach {format_bytes(result.target_bytes)}. "
                f"The smallest possible is {format_bytes(result.final_bytes)}, so that's what was saved.")
        self.notify_saved(save_path, f"{format_bytes(result.final_bytes)} · JPG")

    def _sync_presets(self, value):
        for kb, chip in self.preset_buttons.items():
            chip.setChecked(kb == value)
