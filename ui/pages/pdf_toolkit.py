"""PDF Toolkit page (DESIGN.md §8.5).

Drop PDFs and images → every page becomes a card → reorder / rotate / remove →
Create PDF (all pages) or Extract selected pages. PDF pages are copied unchanged; an optional
size limit recompresses only the photos and scans inside them.
"""

import itertools
import os
from dataclasses import dataclass

from PySide6.QtCore import QLocale, QSize, QThread, QThreadPool, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QTransform
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import QDoubleSpinBox, QFileDialog, QHBoxLayout, QMenu, QVBoxLayout, QWidget

from apps.images_to_pdf.pdf_logic import THUMB_SIZE, PdfOptions, natural_key
from apps.image_compressor.compressor_logic import HEIF_SUPPORTED
from apps.pdf_toolkit.toolkit_logic import (
    IMAGE_EXTENSIONS, PDF_EXTENSIONS, PageRef, PdfOpenError, PdfToolkitProcessor, is_image, is_pdf,
)
from ui.components import (
    DropZone, JobRunner, PageGrid, SegmentedControl, ToolPage, button, format_bytes, label,
)

FILE_FILTER = ("PDFs and images (" + " ".join(f"*{e}" for e in PDF_EXTENSIONS + IMAGE_EXTENSIONS) + ");;"
               "PDF documents (*.pdf)")
FORMATS_LABEL = "PDF, plus images: JPG, PNG, WebP" + (", HEIC" if HEIF_SUPPORTED else "") + "…"
QUALITY = [("Small", "small"), ("Balanced", "balanced"), ("High", "high")]
PAGE_SIZES = [("Letter", "letter"), ("A4", "a4"), ("Fit image", "fit")]
CUSTOM = "custom"
LIMITS = [("Original", None), ("1 MB", 1), ("2 MB", 2), ("5 MB", 5), ("10 MB", 10), ("Custom", CUSTOM)]
LARGE_FILE = 10 * 1024 * 1024  # many upload portals stop here
MB = 1024 * 1024


@dataclass
class ToolkitPage:
    id: int
    path: str
    index: int  # page index in its PDF (0 for images)
    page_count: int  # pages in its source file
    order_key: tuple  # (file added sequence, index) → "original order"
    kind: str = "pdf"  # "pdf" | "image"
    rotation: int = 0
    image: object = None  # PreparedPage for image pages
    image_key: str | None = None  # quality the image was / is being prepared at
    base: QImage | None = None  # unrotated thumbnail
    thumb: QPixmap | None = None
    pending: bool = True

    @property
    def name(self):
        return os.path.basename(self.path)

    @property
    def pending_label(self):
        return "Compressing…" if self.kind == "image" else "Loading…"

    @property
    def detail(self):
        if self.kind == "image":
            return f"Image · {format_bytes(len(self.image.data))}" if self.image else "Image"
        return f"Page {self.index + 1} of {self.page_count}"


def render_thumbnails(path, progress):
    """Worker: render every page of a PDF to a small white-backed QImage."""
    document = QPdfDocument()
    document.load(path)
    for index in range(document.pageCount()):
        points = document.pagePointSize(index)
        scale = THUMB_SIZE / max(points.width(), points.height(), 1)
        size = QSize(max(1, round(points.width() * scale)), max(1, round(points.height() * scale)))
        page = document.render(index, size)
        image = QImage(size, QImage.Format.Format_RGB32)
        image.fill(QColor("white"))  # PDF pages render transparent; paper is white
        painter = QPainter(image)
        painter.drawImage(0, 0, page)
        painter.end()
        progress(index, image)
    document.close()


def _default_page_size():
    us = QLocale.system().measurementSystem() == QLocale.MeasurementSystem.ImperialUSSystem
    return 0 if us else 1


class PdfToolkitPage(ToolPage):
    name = "PDF Toolkit"
    subtitle = "Merge PDFs and images, arrange pages, extract the ones you need, and shrink to fit upload limits."
    description = "Merge, reorder and extract PDF pages, then shrink to a size limit."
    icon_name = "files"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.processor = PdfToolkitProcessor()
        self.entries = {}
        self.infos = {}  # pdf path → PdfInfo
        self._thumbs = {}  # (path, index) → QImage, kept even for removed pages (undo)
        self._ids = itertools.count(1)
        self._files = itertools.count(1)
        self._removed = []
        self._busy = False
        pool = QThreadPool(self)
        pool.setMaxThreadCount(max(2, QThread.idealThreadCount() - 1))
        self.pool = pool
        self.jobs = JobRunner(pool)

        self._build_workspace()
        self._build_inspector()
        self._refresh()

    # ----- layout -----
    def _build_workspace(self):
        self.drop_zone = DropZone("Drop PDFs and images here", multiple=True,
                                  file_filter=FILE_FILTER, formats_label=FORMATS_LABEL)
        self.drop_zone.files_selected.connect(self.add_files)

        self.pages_view = QWidget()
        column = QVBoxLayout(self.pages_view)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        add = button("Add files", "secondary", "plus", "Add more PDFs or images (Ctrl+O)")
        add.clicked.connect(self.open_file)
        toolbar.addWidget(add)
        self.order_button = button("Order", "secondary", "sort", "Change page order")
        self.order_menu = QMenu(self)
        self.order_menu.addAction("Original order", self.restore_order)
        self.order_menu.addAction("Reverse order", self.reverse_order)
        self.order_button.clicked.connect(
            lambda: self.order_menu.exec(self.order_button.mapToGlobal(self.order_button.rect().bottomLeft())))
        toolbar.addWidget(self.order_button)
        toolbar.addSpacing(8)
        hint = label("Drag cards to reorder", "caption")
        hint.setToolTip("Drag cards to reorder · Ctrl+←/→ moves the selection · Del removes it · "
                        "Right-click for more")
        toolbar.addWidget(hint)
        toolbar.addStretch(1)
        self.rotate_left = button("", "icon", "rotate-ccw", "Rotate selected left")
        self.rotate_right = button("", "icon", "rotate-cw", "Rotate selected right")
        self.remove_button = button("", "icon", "trash", "Remove selected (Del)")
        self.rotate_left.clicked.connect(lambda: self.rotate_selected(-90))
        self.rotate_right.clicked.connect(lambda: self.rotate_selected(90))
        self.remove_button.clicked.connect(self.remove_selected)
        for widget in (self.rotate_left, self.rotate_right, self.remove_button):
            toolbar.addWidget(widget)
        column.addLayout(toolbar)

        self.grid = PageGrid(self.entries.get)
        self.grid.files_dropped.connect(self.add_files)
        self.grid.delete_pressed.connect(self.remove_selected)
        self.grid.itemSelectionChanged.connect(self._refresh)
        self.grid.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.grid.customContextMenuRequested.connect(self._context_menu)
        column.addWidget(self.grid, 1)

        self.workspace_stack.addWidget(self.drop_zone)
        self.workspace_stack.addWidget(self.pages_view)

    def _build_inspector(self):
        summary = self.inspector.add_section("Your PDF")
        self.page_count = label("No pages yet", "body")
        summary.body.addWidget(self.page_count)
        size_box = QVBoxLayout()
        size_box.setSpacing(0)
        size_box.addWidget(label("Estimated size", "caption"))
        self.estimate = label("—", "stat")
        size_box.addWidget(self.estimate)
        summary.body.addLayout(size_box)
        self.estimate_note = label("", "caption", word_wrap=True)
        summary.body.addWidget(self.estimate_note)

        file_size = self.inspector.add_section("File size")
        file_size.body.addWidget(label("Keep PDF under", "label"))
        self.limit_control = SegmentedControl([n for n, _ in LIMITS], columns=3)
        self.limit_control.changed.connect(self._limit_changed)
        file_size.body.addWidget(self.limit_control)
        self.custom_limit = QDoubleSpinBox()
        self.custom_limit.setRange(0.1, 500)
        self.custom_limit.setDecimals(1)
        self.custom_limit.setSingleStep(0.5)
        self.custom_limit.setValue(3)
        self.custom_limit.setSuffix(" MB")
        self.custom_limit.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.custom_limit.setToolTip("Largest file size you want, in MB")
        self.custom_limit.valueChanged.connect(self._refresh)
        self.custom_limit.hide()
        file_size.body.addWidget(self.custom_limit)
        file_size.body.addWidget(label("Only photos and scans are compressed. Text stays sharp and selectable.",
                                       "caption", word_wrap=True))

        selection = self.inspector.add_section("Selected pages")
        self.selection_text = label("", "caption", word_wrap=True)
        selection.body.addWidget(self.selection_text)
        self.extract_button = button("Extract selected…", "secondary", "save",
                                     "Save only the selected pages as a new PDF")
        self.extract_button.clicked.connect(self.extract_selected)
        selection.body.addWidget(self.extract_button)

        self.image_section = self.inspector.add_section("Image pages")
        self.image_section.body.addWidget(label("Images are compressed and placed on pages, like in Images to PDF.",
                                                "caption", word_wrap=True))
        self.image_section.body.addWidget(label("Quality", "label"))
        self.quality_control = SegmentedControl([n for n, _ in QUALITY])
        self.quality_control.set_current(1)
        self.quality_control.changed.connect(self._quality_changed)
        self.image_section.body.addWidget(self.quality_control)
        self.image_section.body.addWidget(label("Page size", "label"))
        self.size_control = SegmentedControl([n for n, _ in PAGE_SIZES])
        self.size_control.set_current(_default_page_size())
        self.image_section.body.addWidget(self.size_control)

        self.clear_button = button("Clear", "ghost", "trash", "Remove all pages (Ctrl+R)")
        self.clear_button.clicked.connect(self.reset)
        self.create_button = button("Create PDF", "primary", "file-pdf", "Save all pages as one PDF (Ctrl+S)")
        self.create_button.clicked.connect(self.primary_action)
        self.inspector.actions.addWidget(self.clear_button)
        self.inspector.actions.addWidget(self.create_button, 1)

    # ----- adding files -----
    def add_files(self, paths):
        if self._busy:
            return
        candidates = []
        for path in paths:
            if os.path.isdir(path):
                inside = (os.path.join(path, n) for n in os.listdir(path))
                candidates += sorted((p for p in inside if os.path.isfile(p)), key=natural_key)
            else:
                candidates.append(path)

        known = {os.path.normcase(os.path.abspath(e.path)) for e in self.entries.values()}
        problems, unsupported, duplicates = [], 0, 0
        for path in candidates:
            norm = os.path.normcase(os.path.abspath(path))
            if norm in known:
                duplicates += 1
                continue
            if is_pdf(path):
                try:
                    info = self.processor.inspect(path)
                except PdfOpenError as error:
                    problems.append(f"{os.path.basename(path)} {error}")
                    continue
                self._add_pdf(info)
            elif is_image(path) and os.path.isfile(path):
                self._add_image(path)
            else:
                unsupported += 1
                continue
            known.add(norm)

        notes = []
        if problems:
            notes.append("Left out: " + "; ".join(problems) + ".")
        if unsupported:
            notes.append(f"Skipped {unsupported} file{'s' if unsupported > 1 else ''} that "
                         f"{'aren’t PDFs or images' if unsupported > 1 else 'isn’t a PDF or image'}.")
        if duplicates:
            notes.append(f"Skipped {duplicates} file{'s' if duplicates > 1 else ''} already added.")
        if notes:
            self.inspector.banner.show_message("danger" if problems else "info", " ".join(notes))
        else:
            self.inspector.banner.hide()
        self._refresh()

    def _new_entry(self, **fields):
        entry = ToolkitPage(id=next(self._ids), **fields)
        self.entries[entry.id] = entry
        self.grid.add_page(entry.id)
        return entry

    def _add_pdf(self, info):
        path, count = info.path, info.page_count
        self.infos[path] = info
        sequence = next(self._files)
        for index in range(count):
            self._new_entry(path=path, index=index, page_count=count, order_key=(sequence, index))
        self.jobs.start(render_thumbnails, path,
                        on_progress=lambda index, image, p=path: self._on_thumbnail(p, index, image))

    def _add_image(self, path):
        entry = self._new_entry(path=path, index=0, page_count=1, order_key=(next(self._files), 0), kind="image")
        self._prepare_image(entry)

    def _prepare_image(self, entry):
        quality = QUALITY[self.quality_control.current()][1]
        entry.image_key, entry.pending = quality, True
        self.jobs.start(self.processor.prepare_image, entry.path, quality,
                        on_done=lambda page, error, i=entry.id, q=quality: self._on_image(i, q, page, error))

    def _on_thumbnail(self, path, index, image):
        self._thumbs[(path, index)] = image
        for entry in self.entries.values():
            if entry.kind == "pdf" and entry.path == path and entry.index == index:
                self._set_base(entry, image)
        self.grid.refresh()

    def _on_image(self, page_id, quality, page, error):
        entry = self.entries.get(page_id)
        if entry is None or entry.image_key != quality:
            return
        if error:
            self._drop([page_id])
            self.inspector.banner.show_message("danger", f"Couldn’t read {entry.name}, so it was left out.")
        else:
            entry.image = page
            self._set_base(entry, QImage.fromData(page.thumbnail))
        self._refresh()

    def _set_base(self, entry, image):
        entry.base, entry.pending = image, False
        self._update_thumb(entry)

    @staticmethod
    def _update_thumb(entry):
        if entry.base is None:
            return
        image = entry.base.transformed(QTransform().rotate(entry.rotation)) if entry.rotation else entry.base
        entry.thumb = QPixmap.fromImage(image)

    def _quality_changed(self, *_):
        for entry in self.entries.values():
            if entry.kind == "image":
                self._prepare_image(entry)
        self.grid.refresh()
        self._refresh()

    def _limit_changed(self, *_):
        self.custom_limit.setVisible(LIMITS[self.limit_control.current()][1] == CUSTOM)
        self._refresh()

    def limit_bytes(self):
        value = LIMITS[self.limit_control.current()][1]
        if value == CUSTOM:
            return int(self.custom_limit.value() * MB)
        return value * MB if value else None

    # ----- arranging -----
    def ordered(self, ids=None):
        return [self.entries[i] for i in (ids if ids is not None else self.grid.page_ids()) if i in self.entries]

    def restore_order(self):
        ids = sorted(self.grid.page_ids(), key=lambda i: self.entries[i].order_key)
        self.grid.set_order(ids, self.grid.selected_ids())

    def reverse_order(self):
        self.grid.set_order(list(reversed(self.grid.page_ids())), self.grid.selected_ids())

    def rotate_selected(self, degrees):
        for entry in self.ordered(self.grid.selected_ids()):
            entry.rotation = (entry.rotation + degrees) % 360
            self._update_thumb(entry)
        self.grid.refresh()

    def select_same_file(self):
        paths = {e.path for e in self.ordered(self.grid.selected_ids())}
        for row in range(self.grid.count()):
            item = self.grid.item(row)
            item.setSelected(self.entries[item.data(Qt.ItemDataRole.UserRole)].path in paths)

    def remove_selected(self):
        self._remove(self.grid.selected_ids())

    def _remove(self, ids):
        if not ids or self._busy:
            return
        order = self.grid.page_ids()
        self._removed = [(order.index(i), self.entries[i]) for i in ids]
        self._drop(ids)
        count = len(ids)
        self.toast.show_toast("info", f"Removed {count} page{'s' if count > 1 else ''}", "", "Undo", self._undo_remove)
        self._refresh()

    def _drop(self, ids):
        ids = set(ids)
        for page_id in ids:
            self.entries.pop(page_id, None)
        self.grid.set_order([i for i in self.grid.page_ids() if i not in ids])

    def _undo_remove(self):
        quality = QUALITY[self.quality_control.current()][1]
        for row, entry in sorted(self._removed, key=lambda pair: pair[0]):
            self.entries[entry.id] = entry
            self.grid.add_page(entry.id, row)
            if entry.kind == "pdf" and entry.base is None and (entry.path, entry.index) in self._thumbs:
                self._set_base(entry, self._thumbs[(entry.path, entry.index)])
            if entry.kind == "image" and (entry.image is None or entry.image_key != quality):
                self._prepare_image(entry)  # its result may have been dropped while removed
        self._removed = []
        self.grid.refresh()
        self._refresh()

    def _context_menu(self, pos):
        item = self.grid.itemAt(pos)
        if item is None:
            return
        if not item.isSelected():
            self.grid.clearSelection()
            item.setSelected(True)
        menu = QMenu(self)
        menu.addAction("Move to start", lambda: self.grid.move_selected_to("start"))
        menu.addAction("Move to end", lambda: self.grid.move_selected_to("end"))
        menu.addSeparator()
        menu.addAction("Select all pages from this file", self.select_same_file)
        menu.addAction("Extract selected…", self.extract_selected)
        menu.addSeparator()
        menu.addAction("Rotate left", lambda: self.rotate_selected(-90))
        menu.addAction("Rotate right", lambda: self.rotate_selected(90))
        menu.addSeparator()
        menu.addAction("Remove", self.remove_selected)
        menu.exec(self.grid.viewport().mapToGlobal(pos))

    # ----- shortcuts -----
    def open_file(self):
        self.drop_zone.browse()

    def primary_action(self):
        self._save(self.ordered(), "Save PDF")

    def reset(self):
        self._remove(self.grid.page_ids())

    def extract_selected(self):
        self._save(self.ordered(self.grid.selected_ids()), "Extract selected pages", extracting=True)

    # ----- saving -----
    def _ready(self, pages):
        return bool(pages) and not self._busy and all(p.kind == "pdf" or p.image is not None and not p.pending
                                                      for p in pages)

    def _suggested_name(self, pages, extracting):
        first = os.path.splitext(os.path.basename(pages[0].path))[0]
        if extracting:
            if len({p.path for p in pages}) == 1 and pages[0].kind == "pdf":
                numbers = [p.index + 1 for p in pages]
                span = f"{min(numbers)}-{max(numbers)}" if len(numbers) > 1 else f"{numbers[0]}"
                return f"{first}_pages_{span}.pdf"
            return f"{first}_extract.pdf"
        if len({p.path for p in pages}) == 1:
            return f"{first}_edited.pdf"
        return "Merged.pdf"

    def _save(self, pages, title, extracting=False):
        if not self._ready(pages):
            return
        folder = os.path.dirname(pages[0].path)
        path, _ = QFileDialog.getSaveFileName(self.window(), title,
                                              os.path.join(folder, self._suggested_name(pages, extracting)),
                                              "PDF document (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        refs = [PageRef(p.path, p.index, p.rotation, p.image if p.kind == "image" else None) for p in pages]
        options = PdfOptions(page_size=PAGE_SIZES[self.size_control.current()][1], margin="small")
        self._busy = True
        self.inspector.banner.hide()
        self._refresh()
        self.jobs.start(self.processor.build, refs, path, options, max_bytes=self.limit_bytes(),
                        on_progress=self._on_save_progress, on_done=self._on_saved)

    def _on_save_progress(self, stage, counts):
        done, total = counts
        if stage == "shrink":
            self.create_button.setText(f" Compressing… {round(100 * done / total)}%")
        else:
            self.create_button.setText(f" Saving… {done}/{total}")

    def _on_saved(self, result, error):
        self._busy = False
        self._refresh()
        if error or not result.success:
            self.inspector.banner.show_message("danger", f"Couldn’t save the PDF: {error or result.error}")
            return
        message = f"{result.pages} page{'s' if result.pages > 1 else ''} · {format_bytes(result.size)}"
        shrunk = result.size < result.original_size
        if not result.reached:
            self.inspector.banner.show_message(
                "warning",
                f"Couldn’t get under {format_bytes(result.max_bytes)}. The smallest possible is "
                f"{format_bytes(result.size)}, so that’s what was saved. Most of what’s left is text, fonts "
                f"and drawings, which can’t be compressed without making them blurry.")
        elif shrunk:
            self.inspector.banner.show_message(
                "success", f"Saved {message}, down from {format_bytes(result.original_size)}.")
        else:
            self.inspector.banner.show_message("success", f"Saved {message}.")
        self.notify_saved(result.path, message, open_file=True)

    # ----- state → UI -----
    def _refresh(self, *_):
        pages = self.ordered()
        count = len(pages)
        self.workspace_stack.setCurrentWidget(self.pages_view if count else self.drop_zone)
        has_images = any(p.kind == "image" for p in pages)
        self.image_section.setVisible(has_images)

        if count:
            files = len({p.path for p in pages})
            self.page_count.setText(f"{count} page{'s' if count > 1 else ''} from {files} file{'s' if files > 1 else ''}")
            refs = [PageRef(p.path, p.index, image=p.image) for p in pages if p.kind == "pdf" or p.image]
            waiting = any(p.kind == "image" and p.pending for p in pages)
            estimate, image_part = self.processor.estimate(refs, self.infos)
            self.estimate.setText(("≈ " if waiting else "") + format_bytes(estimate))
            self.estimate_note.setText(self._size_note(estimate, image_part))
            self.estimate_note.setVisible(bool(self.estimate_note.text()))
        else:
            self.page_count.setText("No pages yet")
            self.estimate.setText("—")
            self.estimate_note.hide()

        selected = self.ordered(self.grid.selected_ids())
        if selected:
            self.selection_text.setText(f"{len(selected)} page{'s' if len(selected) > 1 else ''} selected.")
        else:
            self.selection_text.setText("Select pages (Ctrl+click or Shift+click) to save just those as a new PDF.")
        self.extract_button.setEnabled(self._ready(selected))

        pending_images = sum(p.kind == "image" and p.pending for p in pages)
        if not self._busy:
            self.create_button.setText(f" Compressing images… {pending_images}" if pending_images else " Create PDF")
        self.create_button.setEnabled(self._ready(pages))
        self.clear_button.setEnabled(bool(count) and not self._busy)
        self.order_button.setEnabled(count > 1 and not self._busy)
        self.grid.setEnabled(not self._busy)
        for control in (self.quality_control, self.size_control, self.limit_control, self.custom_limit):
            control.setEnabled(not self._busy)
        has_selection = bool(selected) and not self._busy
        for widget in (self.rotate_left, self.rotate_right, self.remove_button):
            widget.setEnabled(has_selection)

    def _size_note(self, estimate, image_part):
        limit = self.limit_bytes()
        if limit is None:
            if estimate > LARGE_FILE:
                return ("That’s a large file. Many upload sites stop at 10 MB, so pick a limit under "
                        "File size to shrink it.")
            return "PDF pages are copied as they are, so text stays sharp and selectable."
        target = format_bytes(limit)
        outlook = self.processor.limit_outlook(estimate, image_part, limit)
        if outlook == "met":
            return f"Already under {target}, so nothing needs compressing."
        if outlook == "text":
            return (f"This is mostly text and drawings, which can’t be compressed, so it may not get under "
                    f"{target}. It’ll be made as small as possible.")
        if outlook == "tight":
            return (f"{target} is very small for this many photos and scans. It’ll be made as small as "
                    "possible, but may not fit.")
        if outlook == "soft":
            return f"Photos and scans will be compressed a lot to fit under {target}, so they’ll look softer."
        return f"Photos and scans will be compressed to fit under {target} when you save."
