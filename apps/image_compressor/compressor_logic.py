import io
import os
from dataclasses import dataclass

from PIL import Image, ImageOps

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
    def __init__(self):
        self.supported_formats = (".png", ".jpg", ".jpeg", ".webp")

    def is_valid(self, file_path):
        return file_path.lower().endswith(self.supported_formats)

    @staticmethod
    def _to_rgb(img):
        """Flatten transparency onto white (a plain RGB convert would turn it black)."""
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.getchannel("A"))
            return background
        return img if img.mode == "RGB" else img.convert("RGB")

    @staticmethod
    def _encode(img, quality):
        buffer = io.BytesIO()
        img.save(buffer, "JPEG", optimize=True, quality=quality)
        return buffer.getvalue()

    def compress_to_size(self, input_path, output_path, target_kb):
        """Save the highest JPEG quality that fits target_kb.

        If even the lowest quality is too big, saves that smallest version and
        returns reached=False so the UI can warn the user.
        """
        target_bytes = target_kb * 1024
        try:
            original_bytes = os.path.getsize(input_path)
            with Image.open(input_path) as source:
                img = self._to_rgb(ImageOps.exif_transpose(source))

            # Binary search: file size grows with quality.
            best_quality, best_data = None, None
            low, high = MIN_QUALITY, MAX_QUALITY
            while low <= high:
                quality = (low + high) // 2
                data = self._encode(img, quality)
                if len(data) <= target_bytes:
                    best_quality, best_data = quality, data
                    low = quality + 1
                else:
                    high = quality - 1

            reached = best_data is not None
            if not reached:
                best_quality, best_data = MIN_QUALITY, self._encode(img, MIN_QUALITY)

            with open(output_path, "wb") as output:
                output.write(best_data)

            return CompressionResult(
                success=True,
                original_bytes=original_bytes,
                final_bytes=len(best_data),
                target_bytes=target_bytes,
                quality=best_quality,
                reached=reached,
            )
        except Exception as error:  # surfaced to the user as a banner
            return CompressionResult(success=False, target_bytes=target_bytes, error=str(error))
