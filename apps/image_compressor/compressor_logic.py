import io
import os
from dataclasses import dataclass

from PIL import Image, ImageOps

try:  # optional: iPhone HEIC/HEIF photos (pip install pillow-heif)
    import pillow_heif

    pillow_heif.register_heif_opener()
    HEIF_SUPPORTED = True
except ImportError:
    HEIF_SUPPORTED = False

HEIF_EXTENSIONS = (".heic", ".heif")
MIN_QUALITY = 5
MAX_QUALITY = 95


@dataclass
class CompressionResult:
    success: bool
    original_bytes: int = 0
    final_bytes: int = 0
    target_bytes: int = 0
    quality: int = 0
    reached: bool = False
    error: str = ""


class ImageProcessor:
    """JPEG compression helpers, shared by the Image Compressor and Images → PDF tools."""

    def __init__(self):
        self.supported_formats = (".png", ".jpg", ".jpeg", ".webp") + (HEIF_EXTENSIONS if HEIF_SUPPORTED else ())

    def is_valid(self, file_path):
        return file_path.lower().endswith(self.supported_formats)

    @staticmethod
    def flatten(img):
        """RGB copy with transparency flattened onto white (a plain RGB convert would turn it black)."""
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.getchannel("A"))
            return background
        return img if img.mode == "RGB" else img.convert("RGB")

    @classmethod
    def load(cls, path, grayscale=False):
        """Open an image upright (EXIF orientation applied), flattened to RGB or grayscale."""
        with Image.open(path) as source:
            img = cls.flatten(ImageOps.exif_transpose(source))
        return img.convert("L") if grayscale else img

    @staticmethod
    def encode(img, quality):
        buffer = io.BytesIO()
        img.save(buffer, "JPEG", optimize=True, quality=quality)
        return buffer.getvalue()

    @classmethod
    def compress_to_bytes(cls, img, target_bytes, max_quality=MAX_QUALITY):
        """Highest JPEG quality that fits target_bytes, found by binary search (size grows with quality).

        Returns (data, quality, reached). If even MIN_QUALITY is too big, returns that smallest
        encoding with reached=False.
        """
        best_quality, best_data = None, None
        low, high = MIN_QUALITY, max_quality
        while low <= high:
            quality = (low + high) // 2
            data = cls.encode(img, quality)
            if len(data) <= target_bytes:
                best_quality, best_data = quality, data
                low = quality + 1
            else:
                high = quality - 1
        if best_data is None:
            return cls.encode(img, MIN_QUALITY), MIN_QUALITY, False
        return best_data, best_quality, True

    def compress_to_size(self, input_path, output_path, target_kb):
        """Save the highest JPEG quality that fits target_kb.

        If even the lowest quality is too big, saves that smallest version and
        returns reached=False so the UI can warn the user.
        """
        target_bytes = target_kb * 1024
        try:
            original_bytes = os.path.getsize(input_path)
            img = self.load(input_path)
            data, quality, reached = self.compress_to_bytes(img, target_bytes)
            with open(output_path, "wb") as output:
                output.write(data)
            return CompressionResult(
                success=True,
                original_bytes=original_bytes,
                final_bytes=len(data),
                target_bytes=target_bytes,
                quality=quality,
                reached=reached,
            )
        except Exception as error:  # surfaced to the user as a banner
            return CompressionResult(success=False, target_bytes=target_bytes, error=str(error))
