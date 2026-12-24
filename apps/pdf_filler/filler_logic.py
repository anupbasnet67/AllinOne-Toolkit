"""Fill PDF: type on top of any PDF (worksheets, applications, forms) and save it.

Typed text, marks and signatures are drawn into an overlay with QPdfWriter (fonts embedded,
text stays selectable) and merged onto the original pages with pypdf. The original
page content is never re-rendered. PDFs that already have form fields get those fields filled
in as well.

Coordinates used by the UI are "display points": the page as it is shown (rotation applied),
1 unit = 1/72 inch, origin top-left.
"""

import base64
import io
import json
import os
import tempfile
from dataclasses import dataclass, field
from datetime import date

from PIL import Image, ImageOps
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QLocale, QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPainterPath, QPdfWriter, QPen,
    QTextLayout, QTextOption,
)
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

from apps.image_compressor.compressor_logic import ImageProcessor
from apps.pdf_toolkit.toolkit_logic import PdfOpenError, PdfToolkitProcessor

FONT_FAMILY = "Arial"  # falls back to the system sans-serif (e.g. Helvetica) where missing
INKS = {"black": "#111111", "blue": "#1a3e9a"}  # document ink, not UI colors
SIZES = (8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36)
DEFAULT_SIZE = 11
SIGNATURE_WIDTH = 150.0  # points, when first placed (about 2 inches)
MIN_BOX_WIDTH = 30.0  # narrowest wrapping text box

# Form field flags (PDF 1.7, 12.7.3.1 / 12.7.4)
FF_READ_ONLY = 1
FF_MULTILINE = 1 << 12
FF_PASSWORD = 1 << 13
FF_FILE_SELECT = 1 << 20
FF_RADIO = 1 << 15
FF_PUSHBUTTON = 1 << 16


def ink_font(size):
    """The font used for typed text, sized so 1 pixel = 1 point (the scene and the PDF use points)."""
    font = QFont(FONT_FAMILY)
    font.setPixelSize(max(1, int(size)))
    font.setStyleHint(QFont.StyleHint.SansSerif)
    return font


def text_metrics(size):
    """(ascent, line height) in points for typed text of `size`."""
    metrics = QFontMetricsF(ink_font(size))
    return metrics.ascent(), metrics.height()


def layout_lines(text, size, width=0):
    """[(line text, baseline y)] for typed text, wrapped to `width` points (0 = no wrapping).

    Uses QTextLayout, the same engine as the on-screen editor, so saved lines break where
    they did on screen.
    """
    font = ink_font(size)
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere if width else QTextOption.WrapMode.NoWrap)
    lines, y = [], 0.0
    for paragraph in text.split("\n"):
        layout = QTextLayout(paragraph, font)
        layout.setTextOption(option)
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width if width else 1e6)
            line.setPosition(QPointF(0, y))
            start, length = line.textStart(), line.textLength()
            lines.append((paragraph[start:start + length].rstrip(), y + line.ascent()))
            y += line.height()
        layout.endLayout()
    return lines


def today_text():
    return QLocale.system().toString(date.today(), QLocale.FormatType.ShortFormat)


def symbol_path(kind, size):
    """A check mark or cross filling a size × size box at the origin."""
    path = QPainterPath()
    if kind == "check":
        path.moveTo(0.12 * size, 0.55 * size)
        path.lineTo(0.40 * size, 0.82 * size)
        path.lineTo(0.90 * size, 0.18 * size)
    else:
        path.moveTo(0.18 * size, 0.18 * size)
        path.lineTo(0.82 * size, 0.82 * size)
        path.moveTo(0.82 * size, 0.18 * size)
        path.lineTo(0.18 * size, 0.82 * size)
    return path


def symbol_pen(size, color):
    pen = QPen(QColor(color), max(1.0, size * 0.12))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


@dataclass(frozen=True)
class Signature:
    """A signature, drawn (strokes) or taken from a photo (an ink mask). Immutable, so undo
    snapshots can share it.

    width, height: the signature's own box; strokes are polylines in that box. A photo
    signature stores a grayscale PNG where white = ink.
    """

    width: float
    height: float
    strokes: tuple = ()
    mask: bytes = b""

    @property
    def aspect(self):
        return self.width / max(self.height, 1e-6)

    @classmethod
    def from_strokes(cls, strokes):
        """Crop drawn strokes to their ink (plus a little padding). None if nothing was drawn."""
        points = [p for stroke in strokes for p in stroke]
        if len(points) < 2:
            return None
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        width, height = max(xs) - min(xs), max(ys) - min(ys)
        if width < 3 and height < 3:
            return None
        pad = max(4.0, 0.08 * max(width, height))
        left, top = min(xs) - pad, min(ys) - pad
        moved = tuple(tuple((round(x - left, 2), round(y - top, 2)) for x, y in stroke) for stroke in strokes if stroke)
        return cls(width + 2 * pad, max(height, width * 0.15) + 2 * pad, moved)

    def to_json(self):
        return json.dumps({"width": self.width, "height": self.height, "strokes": self.strokes,
                           "mask": base64.b64encode(self.mask).decode("ascii")})

    @classmethod
    def from_json(cls, text):
        data = json.loads(text)
        strokes = tuple(tuple(tuple(p) for p in stroke) for stroke in data.get("strokes", ()))
        return cls(float(data["width"]), float(data["height"]), strokes, base64.b64decode(data.get("mask", "")))


def signature_from_image(path):
    """Turn a photo/scan of a signature on paper into an ink-only Signature.

    The paper becomes transparent (Otsu threshold on a contrast-stretched grayscale image),
    the ink keeps its anti-aliased edges, and the result is cropped to the ink. Raises
    ValueError with a message for the UI if no clear signature is found.
    """
    img = ImageOps.autocontrast(ImageProcessor.load(path).convert("L"), cutoff=1)
    img.thumbnail((1600, 1600))
    histogram, total = img.histogram(), img.width * img.height
    total_sum = sum(i * h for i, h in enumerate(histogram))
    best, threshold, weight, running = -1.0, 128, 0, 0
    for level in range(256):  # Otsu: the threshold that best separates ink from paper
        weight += histogram[level]
        if weight == 0 or weight == total:
            continue
        running += level * histogram[level]
        mean_dark, mean_light = running / weight, (total_sum - running) / (total - weight)
        between = weight * (total - weight) * (mean_dark - mean_light) ** 2
        if between > best:
            best, threshold = between, level
    ink = img.point(lambda v: 255 if v <= threshold else 0)
    share = ink.histogram()[255] / total
    if share < 0.002:
        raise ValueError("No signature found. Use a photo of dark ink on light paper.")
    if share > 0.35:
        raise ValueError("That doesn’t look like a signature on plain paper. Crop the photo to just the signature.")
    box = ink.getbbox()
    pad = max(6, int(0.05 * max(box[2] - box[0], box[3] - box[1])))
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(img.width, box[2] + pad), min(img.height, box[3] + pad))
    # Alpha keeps soft edges: full ink below the threshold, fading out towards the paper.
    soft = min(255, threshold + 40)
    alpha = img.crop(box).point(lambda v: 255 if v <= threshold else max(0, int(255 * (soft - v) / max(1, soft - threshold))))
    alpha.thumbnail((1000, 1000))
    buffer = io.BytesIO()
    alpha.save(buffer, "PNG", optimize=True)
    return Signature(float(alpha.width), float(alpha.height), mask=buffer.getvalue())


def paint_signature(painter, signature, rect, color):
    """Draw a signature filling `rect` (keeps its aspect) in `color`."""
    color = QColor(color)
    if signature.strokes:
        scale = rect.width() / signature.width
        pen = QPen(color, max(0.7, rect.height() * 0.035))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for stroke in signature.strokes:
            points = [QPointF(rect.x() + x * scale, rect.y() + y * scale) for x, y in stroke]
            path = QPainterPath(points[0])
            if len(points) == 1:
                path.lineTo(points[0] + QPointF(0.01, 0))
            for i in range(1, len(points)):  # smooth: curve through midpoints
                mid = (points[i - 1] + points[i]) / 2
                path.quadTo(points[i - 1], mid)
            if len(points) > 1:
                path.lineTo(points[-1])
            painter.drawPath(path)
        painter.restore()
    elif signature.mask:
        painter.drawImage(rect, ink_image(signature, color))


def ink_image(signature, color):
    mask = QImage.fromData(signature.mask).convertToFormat(QImage.Format.Format_Grayscale8)
    image = QImage(mask.size(), QImage.Format.Format_ARGB32)
    image.fill(QColor(color))
    image.setAlphaChannel(mask)
    return image


@dataclass
class Mark:
    """Something the user added. x, y: top-left in display points.

    width: for text, the wrapping width (0 = one line per paragraph, no wrapping); for a
    signature, its drawn width (height follows its aspect).
    """

    page: int
    kind: str  # "text" | "check" | "cross" | "signature"
    x: float
    y: float
    text: str = ""
    size: int = DEFAULT_SIZE
    ink: str = "black"
    width: float = 0
    signature: Signature | None = None


@dataclass
class FormField:
    page: int
    name: str  # fully qualified field name
    kind: str  # "text" | "check"
    rect: tuple  # (x, y, w, h) display points
    value: str = ""  # text, or "on"/"" for checkboxes
    on_value: str = "/Yes"  # checkbox export value
    multiline: bool = False
    font_size: float = 0  # 0 = fit to the box


@dataclass
class PageGeometry:
    width: float  # display size in points
    height: float
    matrix: tuple  # display (bottom-up) → PDF user space: (a, b, c, d, e, f)

    def to_display(self, u, v):
        """PDF user-space point → display point (top-down)."""
        a, b, c, d, e, f = self.matrix
        det = a * d - b * c
        x = (d * (u - e) - c * (v - f)) / det
        y = (-b * (u - e) + a * (v - f)) / det
        return x, self.height - y


@dataclass
class FillDocument:
    path: str
    pages: list
    fields: list = field(default_factory=list)
    skipped_fields: int = 0  # radio buttons, lists, … left for a PDF reader


@dataclass
class SaveResult:
    success: bool
    path: str = ""
    marks: int = 0
    fields: int = 0
    size: int = 0
    error: str = ""


def page_geometry(page):
    box = page.cropbox
    left, bottom = float(box.left), float(box.bottom)
    w, h = float(box.width), float(box.height)
    rotation = int(page.get("/Rotate", 0) or 0) % 360
    if rotation == 90:
        return PageGeometry(h, w, (0, 1, -1, 0, w + left, bottom))
    if rotation == 180:
        return PageGeometry(w, h, (-1, 0, 0, -1, w + left, h + bottom))
    if rotation == 270:
        return PageGeometry(h, w, (0, -1, 1, 0, left, h + bottom))
    return PageGeometry(w, h, (1, 0, 0, 1, left, bottom))


def _inherited(widget, key):
    node, depth = widget, 0
    while node is not None and depth < 32:
        if key in node:
            return node[key]
        parent = node.get("/Parent")
        node = parent.get_object() if parent is not None else None
        depth += 1
    return None


def _qualified_name(widget):
    parts, node, depth = [], widget, 0
    while node is not None and depth < 32:
        if "/T" in node:
            parts.append(str(node["/T"]))
        parent = node.get("/Parent")
        node = parent.get_object() if parent is not None else None
        depth += 1
    return ".".join(reversed(parts))


def _font_size(widget):
    appearance = str(_inherited(widget, "/DA") or "")
    tokens = appearance.split()
    for index, token in enumerate(tokens):
        if token == "Tf" and index >= 1:
            try:
                return float(tokens[index - 1])
            except ValueError:
                return 0
    return 0


def read_fields(reader, geometries):
    """Fillable text fields and checkboxes, in page order. Returns (fields, skipped)."""
    fields, skipped, seen = [], 0, set()
    for number, page in enumerate(reader.pages):
        for annotation in page.get("/Annots") or []:
            widget = annotation.get_object()
            if widget.get("/Subtype") != "/Widget":
                continue
            kind, flags = _inherited(widget, "/FT"), int(_inherited(widget, "/Ff") or 0)
            name = _qualified_name(widget)
            if not name or kind is None:
                continue
            if flags & FF_READ_ONLY:
                continue
            rect = [float(v) for v in widget.get("/Rect", [0, 0, 0, 0])]
            geometry = geometries[number]
            corners = [geometry.to_display(u, v) for u in (rect[0], rect[2]) for v in (rect[1], rect[3])]
            xs, ys = [c[0] for c in corners], [c[1] for c in corners]
            box = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
            if box[2] < 2 or box[3] < 2:
                continue
            if kind == "/Tx" and not flags & (FF_PASSWORD | FF_FILE_SELECT):
                if name in seen:
                    continue  # the same field shown twice: fill it once
                seen.add(name)
                value = _inherited(widget, "/V")
                fields.append(FormField(number, name, "text", box, str(value) if value is not None else "",
                                        multiline=bool(flags & FF_MULTILINE), font_size=_font_size(widget)))
            elif kind == "/Btn" and not flags & (FF_RADIO | FF_PUSHBUTTON):
                states = [str(k) for k in (widget.get("/AP", {}).get("/N", {}) or {}).keys()]
                on_value = next((s for s in states if s != "/Off"), "/Yes")
                current = str(widget.get("/AS") or _inherited(widget, "/V") or "/Off")
                fields.append(FormField(number, name, "check", box, "on" if current == on_value else "",
                                        on_value=on_value))
            else:
                skipped += 1
    return fields, skipped


class PdfFillerProcessor:
    def open(self, path):
        """Read a PDF's page geometry and form fields. Raises PdfOpenError with a UI message."""
        reader = PdfToolkitProcessor.open_reader(path)
        try:
            geometries = [page_geometry(p) for p in reader.pages]
        except Exception as error:
            raise PdfOpenError("isn’t a valid PDF") from error
        if not geometries:
            raise PdfOpenError("has no pages")
        try:
            fields, skipped = read_fields(reader, geometries)
        except Exception:
            fields, skipped = [], 0  # unusual forms: still let the user type on top
        return FillDocument(path, geometries, fields, skipped)

    @staticmethod
    def overlay_pdf(document, marks):
        """One overlay page per document page that has marks. Returns (pdf bytes, [page numbers])."""
        pages = sorted({m.page for m in marks})
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        writer = QPdfWriter(buffer)
        writer.setResolution(72)  # 1 device unit = 1 point
        writer.setCreator("All in One Toolkit")

        def set_page(number):
            geometry = document.pages[number]
            size = QPageSize(QSizeF(geometry.width, geometry.height), QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch)
            layout = QPageLayout(size, QPageLayout.Orientation.Portrait, QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Point)
            layout.setMode(QPageLayout.Mode.FullPageMode)
            writer.setPageLayout(layout)

        set_page(pages[0])
        painter = QPainter(writer)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index, number in enumerate(pages):
            if index:
                set_page(number)
                writer.newPage()
            for mark in (m for m in marks if m.page == number):
                color = QColor(INKS.get(mark.ink, INKS["black"]))
                if mark.kind == "text":
                    painter.setFont(ink_font(mark.size))
                    painter.setPen(color)
                    for line, baseline in layout_lines(mark.text, mark.size, mark.width):
                        if line:
                            painter.drawText(QPointF(mark.x, mark.y + baseline), line)
                elif mark.kind == "signature" and mark.signature is not None:
                    height = mark.width / mark.signature.aspect
                    paint_signature(painter, mark.signature, QRectF(mark.x, mark.y, mark.width, height), color)
                else:
                    painter.save()
                    painter.translate(mark.x, mark.y)
                    painter.setPen(symbol_pen(mark.size, color))
                    painter.setBrush(QColor(0, 0, 0, 0))
                    painter.drawPath(symbol_path(mark.kind, mark.size))
                    painter.restore()
        painter.end()
        buffer.close()
        return bytes(data), pages

    def save(self, document, marks, field_values, output_path, progress=None):
        """Write the filled PDF. `field_values`: {field name: text, or "on"/"" for checkboxes}.

        Never raises; errors go in the result.
        """
        try:
            marks = [m for m in marks if m.kind != "text" or m.text.strip()]
            reader = PdfToolkitProcessor.open_reader(document.path)
            writer = PdfWriter(clone_from=reader)

            fields_by_name = {f.name: f for f in document.fields}
            changed = {}
            for name, value in field_values.items():
                info = fields_by_name.get(name)
                if info is None or value == info.value:
                    continue
                if info.kind == "check":
                    changed[name] = info.on_value if value else "/Off"
                else:
                    changed[name] = value
            if changed:
                writer.update_page_form_field_values(None, changed, auto_regenerate=False)
                self._sync_checkbox_states(writer, changed, fields_by_name)
                writer.set_need_appearances_writer(True)  # readers redraw text fields with the new values
            if progress:
                progress(1, 3)

            if marks:
                overlay, pages = self.overlay_pdf(document, marks)
                overlay_reader = PdfReader(io.BytesIO(overlay))
                for overlay_page, number in zip(overlay_reader.pages, pages):
                    writer.pages[number].merge_transformed_page(overlay_page, document.pages[number].matrix)
            if progress:
                progress(2, 3)

            folder = os.path.dirname(os.path.abspath(output_path))
            handle, temp_path = tempfile.mkstemp(suffix=".pdf", dir=folder)
            try:
                with os.fdopen(handle, "wb") as stream:
                    writer.write(stream)
                os.replace(temp_path, output_path)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            if progress:
                progress(3, 3)
            return SaveResult(True, output_path, len(marks), len(changed), os.path.getsize(output_path))
        except PdfOpenError as error:
            return SaveResult(False, output_path, error=f"the PDF {error}")
        except Exception as error:
            return SaveResult(False, output_path, error=str(error) or type(error).__name__)

    @staticmethod
    def _sync_checkbox_states(writer, changed, fields_by_name):
        """Checkboxes show their /AS appearance; keep it in step with the value we set."""
        for page in writer.pages:
            for annotation in page.get("/Annots") or []:
                widget = annotation.get_object()
                if widget.get("/Subtype") != "/Widget":
                    continue
                name = _qualified_name(widget)
                info = fields_by_name.get(name)
                if info is None or info.kind != "check" or name not in changed:
                    continue
                state = NameObject(changed[name])
                widget[NameObject("/AS")] = state
                target = widget if "/T" in widget else widget.get("/Parent", widget).get_object()
                target[NameObject("/V")] = state


def snap_to_line(image, scale, x, y, search_below=16, search_above=4, min_run=36):
    """Find a blank-line underline near a click, for placing text on it.

    `image` is the rendered page (QImage) at `scale` pixels per point; x, y are the click in
    display points. Returns the line's y in points, or None. A line is a mostly dark
    horizontal run at least `min_run` points long that passes under the click.
    """
    if image is None or image.isNull():
        return None
    width, height = image.width(), image.height()
    px = int(x * scale)
    run = int(min_run * scale)
    left, right = max(0, px - run // 4), min(width, px + run)
    if right - left < run // 2:
        return None
    columns = range(left, right, 2)
    best = None
    for row in range(max(0, int((y - search_above) * scale)), min(height, int((y + search_below) * scale))):
        dark = sum(1 for column in columns if QColor(image.pixel(column, row)).lightness() < 150)
        if dark >= len(columns) * 0.85:
            line_y = row / scale
            distance = abs(line_y - y) * (2 if line_y < y else 1)  # people click on or just above a line
            if best is None or distance < best[0]:
                best = (distance, line_y)
    return best[1] if best else None
