import os

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap, QTransform


class ImageCropperProcessor:
    """Image operations used by the Image Cropper interface."""

    def __init__(self):
        self.supported_formats = (".png", ".jpg", ".jpeg", ".webp")

    def is_valid(self, file_path):
        return file_path.lower().endswith(self.supported_formats)

    def load_image(self, file_path):
        """Return a pixmap for a supported, readable image; otherwise None."""
        if not self.is_valid(file_path):
            return None
        pixmap = QPixmap(file_path)
        return pixmap if not pixmap.isNull() else None

    def rotate(self, pixmap, degrees):
        """Return a rotated copy of the source image."""
        if pixmap.isNull():
            return QPixmap()
        return pixmap.transformed(
            QTransform().rotate(degrees), Qt.TransformationMode.SmoothTransformation
        )

    def crop(self, pixmap, crop_rect):
        """Return the selected rectangular region of an image."""
        if pixmap.isNull() or crop_rect.isNull():
            return QPixmap()
        image_bounds = QRect(0, 0, pixmap.width(), pixmap.height())
        return pixmap.copy(crop_rect.normalized().intersected(image_bounds))

    def save(self, pixmap, output_path):
        """Save an image according to the file extension selected by the user."""
        if pixmap.isNull() or not output_path:
            return False
        extension = os.path.splitext(output_path)[1].lower()
        formats = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
        image_format = formats.get(extension)
        image = pixmap.toImage()
        if image_format == "JPEG" and image.hasAlphaChannel():
            # JPEG has no transparency; flatten onto white instead of black.
            flat = QImage(image.size(), QImage.Format.Format_RGB32)
            flat.fill(Qt.GlobalColor.white)
            painter = QPainter(flat)
            painter.drawImage(0, 0, image)
            painter.end()
            image = flat
        return image.save(output_path, image_format)
