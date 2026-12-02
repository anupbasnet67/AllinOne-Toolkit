"""Images → PDF: compress each image (with the Image Compressor's logic), then write a PDF.

The PDF writer embeds the compressed JPEG bytes directly (DCTDecode), so the file size is
essentially the sum of the compressed pages: nothing is re-encoded a second time.
"""

import io
import os
import re
from dataclasses import dataclass, field
from datetime import datetime

from PIL import Image

from apps.image_compressor.compressor_logic import HEIF_EXTENSIONS, HEIF_SUPPORTED, ImageProcessor

SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff") + (
    HEIF_EXTENSIONS if HEIF_SUPPORTED else ()
)

# Longest side in pixels and JPEG quality per preset. Around 200 DPI on a letter page
# (2200 px) keeps handwriting and small print sharp while staying small.
QUALITY_PRESETS = {
    "small": (1600, 60),
    "balanced": (2200, 72),
    "high": (3200, 85),
}
PAGE_SIZES = {"a4": (595.28, 841.89), "letter": (612.0, 792.0)}  # points (1/72 inch)
FIT_LONG_SIDE = 842.0  # "fit image" pages are sized like an A4 long side
MARGINS = {"none": 0.0, "small": 18.0, "normal": 36.0}  # 0, ¼ in, ½ in
PAGE_OVERHEAD = 400  # bytes of PDF structure per page (estimate)
FILE_OVERHEAD = 1200
MIN_LONG_SIDE = 900  # never shrink pages below this when fitting a size limit
THUMB_SIZE = 320


@dataclass
class PreparedPage:
    data: bytes  # JPEG
    width: int
    height: int
    grayscale: bool
    thumbnail: bytes = b""  # small JPEG for the UI
    taken: float = 0.0  # capture time (EXIF) or file modified time


@dataclass
class PdfOptions:
    quality: str = "balanced"
    grayscale: bool = False
    page_size: str = "letter"  # "fit" | "a4" | "letter"
    orientation: str = "auto"  # "auto" | "portrait" | "landscape"
    margin: str = "small"
    max_bytes: int | None = None


@dataclass
class PdfResult:
    success: bool
    path: str = ""
    pages: int = 0
    size: int = 0
    max_bytes: int | None = None
    reached: bool = True
    error: str = ""


@dataclass
class PageSource:
    path: str
    rotation: int = 0  # clockwise degrees
    prepared: PreparedPage | None = None
    extra: dict = field(default_factory=dict)


def is_supported(path):
    return path.lower().endswith(SUPPORTED_EXTENSIONS)


def natural_key(path):
    """'IMG_2' sorts before 'IMG_10'."""
    name = os.path.basename(path).lower()
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", name)]


def estimate_size(pages):
    return FILE_OVERHEAD + sum(len(p.data) + PAGE_OVERHEAD for p in pages)


class ImagesToPdfProcessor:
    def __init__(self):
        self.compressor = ImageProcessor()

    # ----- preparing pages -----
    def load(self, path, rotation, grayscale):
        img = self.compressor.load(path, grayscale)
        if rotation % 360:
            img = img.rotate(-rotation, expand=True)  # PIL rotates counter-clockwise
        return img

    @staticmethod
    def fit_long_side(img, long_side):
        if max(img.size) <= long_side:
            return img
        scale = long_side / max(img.size)
        return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.LANCZOS)

    @staticmethod
    def capture_time(path):
        try:
            with Image.open(path) as img:
                exif = img.getexif()
                stamp = exif.get_ifd(0x8769).get(36867) or exif.get(306)  # DateTimeOriginal, DateTime
            if stamp:
                return datetime.strptime(str(stamp).strip("\x00")[:19], "%Y:%m:%d %H:%M:%S").timestamp()
        except Exception:
            pass
        return os.path.getmtime(path)

    def prepare(self, path, rotation=0, quality="balanced", grayscale=False):
        """Upright, downscaled, compressed page plus a thumbnail. Raises if the image can't be read."""
        long_side, jpeg_quality = QUALITY_PRESETS[quality]
        img = self.fit_long_side(self.load(path, rotation, grayscale), long_side)
        thumb = img.copy()
        thumb.thumbnail((THUMB_SIZE, THUMB_SIZE))
        return PreparedPage(
            data=self.compressor.encode(img, jpeg_quality),
            width=img.width,
            height=img.height,
            grayscale=img.mode == "L",
            thumbnail=self.compressor.encode(thumb, 80),
            taken=self.capture_time(path),
        )

    def fit_under(self, sources, options, progress=None):
        """Re-compress pages so the whole PDF fits options.max_bytes.

        The byte budget is shared by pixel area. Each page uses the compressor's quality search;
        a page that can't fit even at the lowest quality is downscaled and tried again.
        Returns (pages, reached).
        """
        pages = [s.prepared for s in sources]
        if not options.max_bytes or estimate_size(pages) <= options.max_bytes:
            return pages, True

        long_side, max_quality = QUALITY_PRESETS[options.quality]
        budget = options.max_bytes - FILE_OVERHEAD - PAGE_OVERHEAD * len(sources)
        areas = [p.width * p.height for p in pages]
        total_area = sum(areas)
        fitted = []
        for index, (source, area) in enumerate(zip(sources, areas)):
            target = max(4096, int(budget * area / total_area * 0.98))
            img = self.load(source.path, source.rotation, options.grayscale)
            side = long_side
            while True:
                scaled = self.fit_long_side(img, side)
                data, _, reached = self.compressor.compress_to_bytes(scaled, target, max_quality)
                if reached or side <= MIN_LONG_SIDE:
                    break
                side = max(MIN_LONG_SIDE, int(side * 0.8))
            fitted.append(PreparedPage(data, scaled.width, scaled.height, scaled.mode == "L"))
            if progress:
                progress(index + 1, len(sources))
        return fitted, estimate_size(fitted) <= options.max_bytes

    # ----- writing the PDF -----
    @staticmethod
    def page_geometry(page, options):
        """(page_w, page_h, x, y, w, h) in points for one image."""
        margin = MARGINS[options.margin]
        if options.page_size == "fit":
            scale = FIT_LONG_SIDE / max(page.width, page.height)
            w, h = page.width * scale, page.height * scale
            return w + 2 * margin, h + 2 * margin, margin, margin, w, h

        short, long = PAGE_SIZES[options.page_size]
        landscape = (page.width > page.height) if options.orientation == "auto" else options.orientation == "landscape"
        page_w, page_h = (long, short) if landscape else (short, long)
        box_w, box_h = page_w - 2 * margin, page_h - 2 * margin
        scale = min(box_w / page.width, box_h / page.height)
        w, h = page.width * scale, page.height * scale
        return page_w, page_h, (page_w - w) / 2, (page_h - h) / 2, w, h

    @staticmethod
    def _pdf_text(text):
        return b"<FEFF" + text.encode("utf-16-be").hex().upper().encode() + b">"

    def write_pdf(self, pages, options, path, title=""):
        data = self.pdf_bytes(pages, options, title)
        with open(path, "wb") as handle:
            handle.write(data)
        return len(data)

    def pdf_bytes(self, pages, options, title=""):
        """The PDF as bytes, without touching the disk (the PDF toolkit uses this for image pages)."""
        objects = [b"", b""]  # 1: catalog, 2: page tree (filled in at the end)

        def add(body):
            objects.append(body)
            return len(objects)

        def stream(header, data):
            return header + b" /Length %d >>\nstream\n" % len(data) + data + b"\nendstream"

        kids = []
        for page in pages:
            page_w, page_h, x, y, w, h = self.page_geometry(page, options)
            color_space = b"/DeviceGray" if page.grayscale else b"/DeviceRGB"
            image_id = add(stream(
                b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s "
                b"/BitsPerComponent 8 /Filter /DCTDecode" % (page.width, page.height, color_space),
                page.data,
            ))
            content = b"q %.2f 0 0 %.2f %.2f %.2f cm /Im0 Do Q" % (w, h, x, y)
            content_id = add(stream(b"<<", content))
            kids.append(add(
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] "
                b"/Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>"
                % (page_w, page_h, image_id, content_id)
            ))
        objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        objects[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (
            b" ".join(b"%d 0 R" % k for k in kids), len(kids))
        now = datetime.now().strftime("D:%Y%m%d%H%M%S")
        info_id = add(b"<< /Title %s /Producer %s /CreationDate (%s) >>" % (
            self._pdf_text(title), self._pdf_text("All in One Toolkit"), now.encode()))

        out = io.BytesIO()
        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for number, body in enumerate(objects, start=1):
            offsets.append(out.tell())
            out.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")
        xref = out.tell()
        out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
        for offset in offsets:
            out.write(b"%010d 00000 n \n" % offset)
        out.write(b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                  % (len(objects) + 1, info_id, xref))
        return out.getvalue()

    def create(self, sources, options, path, progress=None):
        """Fit the size limit (if any) and write the PDF. Never raises; errors go in the result."""
        try:
            pages, reached = self.fit_under(sources, options, progress)
            title = os.path.splitext(os.path.basename(path))[0]
            size = self.write_pdf(pages, options, path, title)
            return PdfResult(True, path, len(pages), size, options.max_bytes, reached)
        except Exception as error:
            return PdfResult(False, path, error=str(error), max_bytes=options.max_bytes)
