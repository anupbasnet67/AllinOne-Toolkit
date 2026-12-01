"""Images → PDF page (DESIGN.md §8.4).

Flow: add many images at once → each is compressed in the background (thumbnail + size appear
on its card) → reorder / rotate / remove → one click creates the PDF from the already-compressed
pages (re-compressed further only if a size limit needs it).
"""

import itertools
import os
from dataclasses import dataclass

from PySide6.QtCore import QLocale, QObject, QRunnable, QThread, QThreadPool, Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QMenu, QVBoxLayout, QWidget

from apps.images_to_pdf.pdf_logic import (
    HEIF_SUPPORTED, SUPPORTED_EXTENSIONS, ImagesToPdfProcessor, PageSource, PdfOptions,
    estimate_size, is_supported, natural_key,
)
from ui.components import DropZone, PageGrid, SegmentedControl, ToolPage, button, format_bytes, label

FILE_FILTER = "Images (" + " ".join(f"*{ext}" for ext in SUPPORTED_EXTENSIONS) + ")"
FORMATS_LABEL = "JPG, PNG, WebP, BMP, TIFF, GIF" + (", HEIC" if HEIF_SUPPORTED else "")

QUALITY = [("Small", "small"), ("Balanced", "balanced"), ("High", "high")]
QUALITY_HINTS = {
    "small": "Up to 1600 px. Smallest file, fine for most upload portals.",
    "balanced": "Up to 2200 px (about 200 DPI). Sharp text, small file.",
    "high": "Up to 3200 px. For detailed diagrams or printing.",
}
LIMITS = [("No limit", None), ("2 MB", 2), ("5 MB", 5), ("10 MB", 10)]
PAGE_SIZES = [("Letter", "letter"), ("A4", "a4"), ("Fit image", "fit")]
ORIENTATIONS = [("Auto", "auto"), ("Portrait", "portrait"), ("Landscape", "landscape")]
MARGINS = [("None", "none"), ("Small", "small"), ("Normal", "normal")]
SORTS = [
    ("Name (A → Z)", "name", False),
    ("Name (Z → A)", "name", True),
    ("Date taken (oldest first)", "date", False),
    ("Date taken (newest first)", "date", True),
    (None, None, None),
    ("Reverse order", "reverse", False),
]


@dataclass
class PageEntry:
    id: int
    path: str
    original_bytes: int
    rotation: int = 0
    prepared: object = None  # PreparedPage for `key`
    thumb: QPixmap | None = None
    key: tuple | None = None  # settings the current/pending preparation is for
    pending: bool = True

    @property
    def name(self):
        return os.path.basename(self.path)

    @property
    def detail(self):
        if self.prepared is not None and not self.pending:
            return f"{format_bytes(len(self.prepared.data))} · was {format_bytes(self.original_bytes)}"
        return f"{format_bytes(self.original_bytes)} original"


class _Signals(QObject):
    prepared = Signal(int, object, object, str)  # page id, key, PreparedPage | None, error
    progress = Signal(int, int)
    created = Signal(object)


class _PrepareJob(QRunnable):
    def __init__(self, processor, entry, key):
        super().__init__()
        self.processor, self.page_id, self.path, self.key = processor, entry.id, entry.path, key
        self.signals = _Signals()

    def run(self):
        rotation, quality, grayscale = self.key
        try:
            page = self.processor.prepare(self.path, rotation, quality, grayscale)
            self.signals.prepared.emit(self.page_id, self.key, page, "")
        except Exception as error:
            self.signals.prepared.emit(self.page_id, self.key, None, str(error) or type(error).__name__)


class _CreateJob(QRunnable):
    def __init__(self, processor, sources, options, path):
        super().__init__()
        self.processor, self.sources, self.options, self.path = processor, sources, options, path
        self.signals = _Signals()

    def run(self):
        result = self.processor.create(self.sources, self.options, self.path, self.signals.progress.emit)
        self.signals.created.emit(result)


def _default_page_size():
    us = QLocale.system().measurementSystem() == QLocale.MeasurementSystem.ImperialUSSystem
    return 0 if us else 1  # Letter in the US, A4 elsewhere


class ImagesToPdfPage(ToolPage):
    name = "Images to PDF"
    subtitle = "Add all your images at once, put them in order, and create one small PDF."
    description = "Turn photos of homework or notes into one small, ordered PDF, ready to upload."
    icon_name = "file-pdf"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.processor = ImagesToPdfProcessor()
        self.entries = {}
        self._ids = itertools.count(1)
        self._jobs = {}
        self._creating = False
        self._removed = []
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(max(2, QThread.idealThreadCount() - 1))

        self._build_workspace()
        self._build_inspector()
        self._refresh()

    # ----- layout -----
    def _build_workspace(self):
        self.drop_zone = DropZone("Drop all your images here", multiple=True,
                                  file_filter=FILE_FILTER, formats_label=FORMATS_LABEL)
        self.drop_zone.files_selected.connect(self.add_files)

        self.pages_view = QWidget()
        column = QVBoxLayout(self.pages_view)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        add = button("Add images", "secondary", "plus", "Add more images (Ctrl+O)")
        add.clicked.connect(self.open_file)
        toolbar.addWidget(add)
        self.sort_button = button("Sort", "secondary", "sort", "Sort pages")
        self.sort_menu = QMenu(self)
        for text, mode, reverse in SORTS:
            if text is None:
                self.sort_menu.addSeparator()
            else:
                self.sort_menu.addAction(text, lambda m=mode, r=reverse: self.sort_pages(m, r))
        self.sort_button.clicked.connect(
            lambda: self.sort_menu.exec(self.sort_button.mapToGlobal(self.sort_button.rect().bottomLeft())))
        toolbar.addWidget(self.sort_button)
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
        self.grid.itemSelectionChanged.connect(self._update_selection_actions)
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
        self.estimate_note.hide()
        summary.body.addWidget(self.estimate_note)

        quality = self.inspector.add_section("Size & quality")
        self.quality_control = SegmentedControl([n for n, _ in QUALITY])
        self.quality_control.set_current(1)
        self.quality_control.changed.connect(self._settings_changed)
        quality.body.addWidget(self.quality_control)
        self.quality_hint = label("", "caption", word_wrap=True)
        quality.body.addWidget(self.quality_hint)
        quality.body.addWidget(label("Keep PDF under", "label"))
        self.limit_control = SegmentedControl([n for n, _ in LIMITS])
        self.limit_control.changed.connect(self._refresh)
        quality.body.addWidget(self.limit_control)
        quality.body.addWidget(label("Color", "label"))
        self.color_control = SegmentedControl(["Color", "Black & white"])
        self.color_control.changed.connect(self._settings_changed)
        quality.body.addWidget(self.color_control)
        quality.body.addWidget(label("Black & white makes notes and handwriting smaller and easier to read.",
                                     "caption", word_wrap=True))

        layout = self.inspector.add_section("Page layout")
        layout.body.addWidget(label("Page size", "label"))
        self.size_control = SegmentedControl([n for n, _ in PAGE_SIZES])
        self.size_control.set_current(_default_page_size())
        self.size_control.changed.connect(self._refresh)
        layout.body.addWidget(self.size_control)
        self.orientation_label = label("Orientation", "label")
        layout.body.addWidget(self.orientation_label)
        self.orientation_control = SegmentedControl([n for n, _ in ORIENTATIONS])
        layout.body.addWidget(self.orientation_control)
        layout.body.addWidget(label("Margins", "label"))
        self.margin_control = SegmentedControl([n for n, _ in MARGINS])
        self.margin_control.set_current(1)
        layout.body.addWidget(self.margin_control)
        self.settings_controls = [self.quality_control, self.limit_control, self.color_control,
                                  self.size_control, self.orientation_control, self.margin_control]

        self.clear_button = button("Clear", "ghost", "trash", "Remove all pages (Ctrl+R)")
        self.clear_button.clicked.connect(self.reset)
        self.create_button = button("Create PDF", "primary", "file-pdf", "Create the PDF (Ctrl+S)")
        self.create_button.clicked.connect(self.primary_action)
        self.inspector.actions.addWidget(self.clear_button)
        self.inspector.actions.addWidget(self.create_button, 1)

    # ----- settings -----
    def options(self):
        return PdfOptions(
            quality=QUALITY[self.quality_control.current()][1],
            grayscale=self.color_control.current() == 1,
            page_size=PAGE_SIZES[self.size_control.current()][1],
            orientation=ORIENTATIONS[self.orientation_control.current()][1],
            margin=MARGINS[self.margin_control.current()][1],
            max_bytes=self._limit_bytes(),
        )

    def _limit_bytes(self):
        megabytes = LIMITS[self.limit_control.current()][1]
        return megabytes * 1024 * 1024 if megabytes else None

    def _key(self, entry):
        return entry.rotation, QUALITY[self.quality_control.current()][1], self.color_control.current() == 1

    def _settings_changed(self, *_):
        for entry in self.entries.values():
            if entry.key != self._key(entry):
                self._prepare(entry)
        self.grid.refresh()
        self._refresh()

    # ----- adding & preparing pages -----
    def add_files(self, paths):
        if self._creating:
            return
        candidates = []
        for path in paths:
            if os.path.isdir(path):  # a dropped folder adds its images, in natural name order
                inside = [os.path.join(path, n) for n in os.listdir(path)]
                candidates += sorted((p for p in inside if os.path.isfile(p)), key=natural_key)
            else:
                candidates.append(path)

        known = {os.path.normcase(os.path.abspath(e.path)) for e in self.entries.values()}
        unsupported = duplicates = added = 0
        for path in candidates:
            norm = os.path.normcase(os.path.abspath(path))
            if not is_supported(path) or not os.path.isfile(path):
                unsupported += 1
                continue
            if norm in known:
                duplicates += 1
                continue
            known.add(norm)
            entry = PageEntry(next(self._ids), path, os.path.getsize(path))
            self.entries[entry.id] = entry
            self.grid.add_page(entry.id)
            self._prepare(entry)
            added += 1

        skipped = []
        if unsupported:
            skipped.append(f"{unsupported} file{'s' if unsupported > 1 else ''} that "
                           f"{'aren’t images' if unsupported > 1 else 'isn’t an image'}")
        if duplicates:
            skipped.append(f"{duplicates} image{'s' if duplicates > 1 else ''} already added")
        if skipped:
            self.inspector.banner.show_message("info", "Skipped " + " and ".join(skipped) + ".")
        elif added:
            self.inspector.banner.hide()
        self._refresh()

    def _prepare(self, entry):
        key = self._key(entry)
        entry.key, entry.pending = key, True
        job = _PrepareJob(self.processor, entry, key)
        job.signals.prepared.connect(self._on_prepared)
        self._jobs[(entry.id, key)] = job  # keep the signals object alive until it reports back
        self.pool.start(job)

    def _on_prepared(self, page_id, key, page, error):
        self._jobs.pop((page_id, key), None)
        entry = self.entries.get(page_id)
        if entry is None or entry.key != key:
            return  # removed, or settings changed since: a newer job is coming
        if error:
            self._drop_entries([page_id])
            self.inspector.banner.show_message("danger", f"Couldn’t read {entry.name}, so it was left out.")
            self._refresh()
            return
        entry.prepared, entry.pending = page, False
        entry.thumb = QPixmap.fromImage(QImage.fromData(page.thumbnail))
        self.grid.refresh()
        self._refresh()

    # ----- arranging -----
    def ordered(self):
        return [self.entries[i] for i in self.grid.page_ids() if i in self.entries]

    def sort_pages(self, mode, reverse=False):
        ids = self.grid.page_ids()
        if mode == "reverse":
            ids.reverse()
        elif mode == "name":
            ids.sort(key=lambda i: natural_key(self.entries[i].path), reverse=reverse)
        else:
            def taken(i):
                entry = self.entries[i]
                return entry.prepared.taken if entry.prepared else os.path.getmtime(entry.path)
            ids.sort(key=taken, reverse=reverse)
        self.grid.set_order(ids, self.grid.selected_ids())

    def rotate_selected(self, degrees):
        for page_id in self.grid.selected_ids():
            entry = self.entries[page_id]
            entry.rotation = (entry.rotation + degrees) % 360
            self._prepare(entry)
        self.grid.refresh()
        self._refresh()

    def remove_selected(self):
        self._remove(self.grid.selected_ids())

    def _remove(self, ids):
        if not ids or self._creating:
            return
        order = self.grid.page_ids()
        self._removed = [(order.index(i), self.entries[i]) for i in ids]
        self._drop_entries(ids)
        count = len(ids)
        self.toast.show_toast("info", f"Removed {count} page{'s' if count > 1 else ''}", "",
                              "Undo", self._undo_remove)
        self._refresh()

    def _drop_entries(self, ids):
        ids = set(ids)
        for page_id in ids:
            self.entries.pop(page_id, None)
        self.grid.set_order([i for i in self.grid.page_ids() if i not in ids])

    def _undo_remove(self):
        for row, entry in sorted(self._removed, key=lambda pair: pair[0]):
            self.entries[entry.id] = entry
            self.grid.add_page(entry.id, row)
            if entry.pending or entry.key != self._key(entry):
                self._prepare(entry)  # its result may have been discarded while it was removed
        self._removed = []
        self.grid.refresh()
        self._refresh()

    def _context_menu(self, pos):
        if self.grid.itemAt(pos) is None:
            return
        if not self.grid.itemAt(pos).isSelected():
            self.grid.clearSelection()
            self.grid.itemAt(pos).setSelected(True)
        menu = QMenu(self)
        menu.addAction("Move to start", lambda: self.grid.move_selected_to("start"))
        menu.addAction("Move to end", lambda: self.grid.move_selected_to("end"))
        menu.addSeparator()
        menu.addAction("Rotate left", lambda: self.rotate_selected(-90))
        menu.addAction("Rotate right", lambda: self.rotate_selected(90))
        menu.addSeparator()
        menu.addAction("Remove", self.remove_selected)
        menu.exec(self.grid.viewport().mapToGlobal(pos))

    # ----- shortcuts (ToolPage hooks) -----
    def open_file(self):
        self.drop_zone.browse()

    def primary_action(self):
        self.create_pdf()

    def reset(self):
        self._remove(self.grid.page_ids())

    # ----- creating the PDF -----
    def create_pdf(self):
        pages = self.ordered()
        if not pages or self._creating or any(p.pending for p in pages):
            return
        folder = os.path.dirname(pages[0].path)
        path, _ = QFileDialog.getSaveFileName(self.window(), "Save PDF", os.path.join(folder, "Document.pdf"),
                                              "PDF document (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        sources = [PageSource(p.path, p.rotation, p.prepared) for p in pages]
        self._creating = True
        self.inspector.banner.hide()
        self._refresh()
        job = _CreateJob(self.processor, sources, self.options(), path)
        job.signals.progress.connect(
            lambda done, total: self.create_button.setText(f" Fitting size limit… {done}/{total}"))
        job.signals.created.connect(self._on_created)
        self._create_job = job
        self.pool.start(job)

    def _on_created(self, result):
        self._creating = False
        self._create_job = None
        self._refresh()
        if not result.success:
            self.inspector.banner.show_message("danger", f"Couldn’t create the PDF: {result.error}")
            return
        if result.reached:
            self.inspector.banner.show_message(
                "success", f"Created a {result.pages}-page PDF · {format_bytes(result.size)}.")
        else:
            self.inspector.banner.show_message(
                "warning",
                f"Couldn’t get under {format_bytes(result.max_bytes)}. The smallest possible is "
                f"{format_bytes(result.size)}, so that’s what was saved. Try fewer pages or Black & white.")
        self.notify_saved(result.path, f"{result.pages} pages · {format_bytes(result.size)}", open_file=True)

    # ----- state → UI -----
    def _update_selection_actions(self):
        has_selection = bool(self.grid.selectedItems()) and not self._creating
        for widget in (self.rotate_left, self.rotate_right, self.remove_button):
            widget.setEnabled(has_selection)

    def _refresh(self, *_):
        pages = self.ordered()
        count = len(pages)
        self.workspace_stack.setCurrentWidget(self.pages_view if count else self.drop_zone)
        self.quality_hint.setText(QUALITY_HINTS[QUALITY[self.quality_control.current()][1]])
        fit = PAGE_SIZES[self.size_control.current()][1] == "fit"
        self.orientation_label.setVisible(not fit)
        self.orientation_control.setVisible(not fit)

        pending = sum(p.pending for p in pages)
        ready = [p.prepared for p in pages if not p.pending]
        if not count:
            self.page_count.setText("No pages yet")
            self.estimate.setText("—")
            self.estimate_note.hide()
        else:
            original = sum(p.original_bytes for p in pages)
            self.page_count.setText(f"{count} page{'s' if count > 1 else ''} · originals {format_bytes(original)}")
            estimate = estimate_size(ready) if ready else 0
            limit = self._limit_bytes()
            if pending:
                self.estimate.setText("…" if not ready else f"≈ {format_bytes(estimate)}")
                note = f"Still compressing {pending} of {count}…"
            elif limit and estimate > limit:
                self.estimate.setText(format_bytes(estimate))
                note = f"Will be reduced to fit under {format_bytes(limit)} when you create it."
            else:
                self.estimate.setText(format_bytes(estimate))
                saved = max(0, round(100 * (1 - estimate / original))) if original else 0
                note = f"{saved}% smaller than the original images."
            self.estimate_note.setText(note)
            self.estimate_note.show()

        if self._creating:
            text = " Creating PDF…"
        elif pending:
            text = f" Compressing {count - pending} of {count}…"
        else:
            text = " Create PDF"
        if not (self._creating and self.create_button.text().startswith(" Fitting")):
            self.create_button.setText(text)
        self.create_button.setEnabled(bool(count) and not pending and not self._creating)
        self.clear_button.setEnabled(bool(count) and not self._creating)
        self.sort_button.setEnabled(count > 1 and not self._creating)
        for control in self.settings_controls:
            control.setEnabled(not self._creating)
        self.grid.setEnabled(not self._creating)
        self._update_selection_actions()
