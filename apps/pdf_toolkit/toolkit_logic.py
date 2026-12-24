"""PDF toolkit: combine pages from PDFs and images in any order, with rotation.

PDF pages are copied as they are (text stays sharp and selectable; nothing is re-rendered).
Image pages are compressed and laid out by the Images → PDF logic. With a size limit, the
photos and scans inside the result are recompressed to fit (shrink_logic).
"""

import io
import logging
import os
import tempfile
from dataclasses import dataclass

from pypdf import PdfReader, PdfWriter

from apps.images_to_pdf.pdf_logic import (
    FILE_OVERHEAD, PAGE_OVERHEAD, SUPPORTED_EXTENSIONS as IMAGE_EXTENSIONS, ImagesToPdfProcessor, PdfOptions,
    PreparedPage,
)
from apps.pdf_toolkit import shrink_logic

PDF_EXTENSIONS = (".pdf",)

# pypdf logs warnings about damaged files to the console; the UI already explains them.
logging.getLogger("pypdf").setLevel(logging.ERROR)


class PdfOpenError(Exception):
    """A PDF that can't be used. The message completes 'name.pdf …' for the UI."""


@dataclass
class PdfInfo:
    path: str
    page_count: int
    size: int
    was_encrypted: bool = False
    image_bytes: int = 0  # bytes in images that a size limit could recompress


@dataclass
class PageRef:
    """One page of the output: page `index` of a PDF, or a prepared image."""

    path: str
    index: int = 0
    rotation: int = 0  # extra clockwise rotation, multiple of 90
    image: PreparedPage | None = None


@dataclass
class BuildResult:
    success: bool
    path: str = ""
    pages: int = 0
    size: int = 0
    error: str = ""
    max_bytes: int | None = None
    reached: bool = True
    original_size: int = 0  # size before fitting the limit


def is_pdf(path):
    return path.lower().endswith(PDF_EXTENSIONS)


def is_image(path):
    return path.lower().endswith(IMAGE_EXTENSIONS)


class PdfToolkitProcessor:
    def __init__(self):
        self.images = ImagesToPdfProcessor()

    @staticmethod
    def open_reader(path):
        try:
            reader = PdfReader(path)
        except Exception as error:
            raise PdfOpenError("isn’t a valid PDF") from error
        if reader.is_encrypted:
            # Many PDFs are "encrypted" only to restrict editing and open without a password.
            try:
                unlocked = reader.decrypt("")
            except Exception:
                unlocked = 0
            if not unlocked:
                raise PdfOpenError("is password-protected")
        return reader

    def inspect(self, path):
        reader = self.open_reader(path)
        try:
            count = len(reader.pages)
        except Exception as error:
            raise PdfOpenError("isn’t a valid PDF") from error
        if count == 0:
            raise PdfOpenError("has no pages")
        try:
            images = shrink_logic.image_bytes(reader)
        except Exception:
            images = 0  # only used for the estimate
        return PdfInfo(path, count, os.path.getsize(path), reader.is_encrypted, images)

    def prepare_image(self, path, quality="balanced"):
        return self.images.prepare(path, 0, quality, False)

    @staticmethod
    def estimate(refs, infos):
        """(size, image part): rough output size and how much of it is images a limit can shrink.

        Each PDF page costs its file's average page size; `infos` maps path → PdfInfo.
        """
        size, image_part = FILE_OVERHEAD, 0
        for ref in refs:
            if ref.image is not None:
                size += len(ref.image.data) + PAGE_OVERHEAD
                image_part += len(ref.image.data)
            else:
                info = infos.get(ref.path)
                pages = max(1, info.page_count if info else 1)
                total = info.size if info else os.path.getsize(ref.path)
                size += total / pages
                image_part += (info.image_bytes if info else 0) / pages
        return int(size), int(min(image_part, size))

    @staticmethod
    def limit_outlook(size, image_part, limit):
        """How a size limit is likely to go, for the UI's note (rough; the save decides).

        "met": already under · "easy": fits with good-looking photos · "soft": fits, but photos
        get noticeably softer · "tight": photos would need to shrink more than they can ·
        "text": text, fonts and drawings alone are about as big as the limit.
        """
        if size <= limit:
            return "met"
        fixed = size - image_part  # can't be compressed
        if fixed > limit * 0.9:
            return "text"
        if fixed + image_part * 0.03 > limit:
            return "tight"
        if fixed + image_part * 0.12 > limit:
            return "soft"
        return "easy"

    def build(self, refs, output_path, image_options=None, progress=None, max_bytes=None):
        """Write `refs` in order to output_path. Never raises; errors go in the result.

        progress(stage, (done, total)) with stage "pages" or "shrink". With max_bytes, images
        are recompressed to fit; if that's impossible the smallest version is saved and the
        result says reached=False.
        """
        image_options = image_options or PdfOptions()
        try:
            writer = PdfWriter()
            readers = {}
            for number, ref in enumerate(refs, start=1):
                if ref.image is not None:
                    data = self.images.pdf_bytes([ref.image], image_options)
                    source = PdfReader(io.BytesIO(data)).pages[0]
                else:
                    if ref.path not in readers:
                        readers[ref.path] = self.open_reader(ref.path)
                    source = readers[ref.path].pages[ref.index]
                page = writer.add_page(source)
                if ref.rotation % 360:
                    page.rotate(ref.rotation % 360)
                if progress:
                    progress("pages", (number, len(refs)))
            writer.compress_identical_objects()  # defaults: merge duplicates, drop unused objects
            title = os.path.splitext(os.path.basename(output_path))[0]
            writer.add_metadata({"/Title": title, "/Producer": "All in One Toolkit"})

            def serialize():
                buffer = io.BytesIO()
                writer.write(buffer)
                return buffer.getvalue()

            data = serialize()
            original_size, reached = len(data), True
            if max_bytes and len(data) > max_bytes:
                shrink_progress = (lambda done, total: progress("shrink", (done, total))) if progress else None
                data, reached = shrink_logic.shrink(writer, serialize, max_bytes, shrink_progress)

            # Write beside the target, then swap in: saving over an input file is safe.
            folder = os.path.dirname(os.path.abspath(output_path))
            handle, temp_path = tempfile.mkstemp(suffix=".pdf", dir=folder)
            try:
                with os.fdopen(handle, "wb") as stream:
                    stream.write(data)
                os.replace(temp_path, output_path)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            return BuildResult(True, output_path, len(refs), len(data), max_bytes=max_bytes, reached=reached,
                               original_size=original_size)
        except PdfOpenError as error:
            return BuildResult(False, output_path, error=f"a source file {error}", max_bytes=max_bytes)
        except Exception as error:
            return BuildResult(False, output_path, error=str(error) or type(error).__name__, max_bytes=max_bytes)
