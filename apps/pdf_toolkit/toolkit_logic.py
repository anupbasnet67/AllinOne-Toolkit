"""PDF toolkit: combine pages from PDFs and images in any order, with rotation.

PDF pages are copied as they are (text stays sharp and selectable; nothing is re-rendered).
Image pages are compressed and laid out by the Images → PDF logic.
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
        return PdfInfo(path, count, os.path.getsize(path), reader.is_encrypted)

    def prepare_image(self, path, quality="balanced"):
        return self.images.prepare(path, 0, quality, False)

    @staticmethod
    def estimate(refs, page_counts):
        """Rough output size: each PDF page costs its file's average page size."""
        size = FILE_OVERHEAD
        for ref in refs:
            if ref.image is not None:
                size += len(ref.image.data) + PAGE_OVERHEAD
            else:
                size += os.path.getsize(ref.path) / max(1, page_counts.get(ref.path, 1))
        return int(size)

    def build(self, refs, output_path, image_options=None, progress=None):
        """Write `refs` in order to output_path. Never raises; errors go in the result."""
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
                    progress(number, len(refs))
            writer.compress_identical_objects()  # defaults: merge duplicates, drop unused objects
            title = os.path.splitext(os.path.basename(output_path))[0]
            writer.add_metadata({"/Title": title, "/Producer": "All in One Toolkit"})

            # Write beside the target, then swap in: saving over an input file is safe.
            folder = os.path.dirname(os.path.abspath(output_path))
            handle, temp_path = tempfile.mkstemp(suffix=".pdf", dir=folder)
            try:
                with os.fdopen(handle, "wb") as stream:
                    writer.write(stream)
                os.replace(temp_path, output_path)
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            return BuildResult(True, output_path, len(refs), os.path.getsize(output_path))
        except PdfOpenError as error:
            return BuildResult(False, output_path, error=f"a source file {error}")
        except Exception as error:
            return BuildResult(False, output_path, error=str(error) or type(error).__name__)
