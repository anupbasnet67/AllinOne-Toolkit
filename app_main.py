from ui_all_in_one import Ui_MainWindow
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QSlider, QSpinBox, QVBoxLayout, QWidget,
)
from PySide6.QtCore import QEvent, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QIntValidator, QPainter, QPen, QPixmap
from apps.image_compressor.compressor_logic import ImageProcessor
from apps.image_cropper.cropper_logic import ImageCropperProcessor
import os


class CropCanvas(QWidget):
    """Interactive image surface that keeps the crop selection in image pixels."""

    crop_changed = Signal(QPixmap)
    file_dropped = Signal(str)

    def __init__(self, processor, parent=None):
        super().__init__(parent)
        self.processor = processor
        # Keep this usable even when the toolkit sidebar is expanded.
        self.setMinimumSize(330, 300)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setStyleSheet(
            "CropCanvas { background: #f1f3f5; border: 1px solid #ACACAC; border-radius: 4px; }"
            "CropCanvas[drag_active='true'] { border: 2px dashed #0093ef; background: #f0f8ff; }"
        )
        self.original_pixmap = QPixmap()
        self.pixmap = QPixmap()
        self.selection = QRect()
        self.drag_start = None
        self.aspect_ratio = None
        self.zoom = 1.0

    def load_image(self, path):
        loaded = self.processor.load_image(path)
        if loaded is None:
            return False
        self.original_pixmap = loaded
        self.pixmap = loaded
        self.reset_selection()
        return True

    def reset_selection(self):
        if not self.pixmap.isNull():
            self.selection = QRect(0, 0, self.pixmap.width(), self.pixmap.height())
        self.update()
        self.emit_crop()

    def reset_image(self):
        self.pixmap = self.original_pixmap
        self.zoom = 1.0
        self.reset_selection()

    def clear_image(self):
        """Return the canvas to its unloaded state for the next crop."""
        self.original_pixmap = QPixmap()
        self.pixmap = QPixmap()
        self.selection = QRect()
        self.drag_start = None
        self.aspect_ratio = None
        self.zoom = 1.0
        self.update()

    def set_zoom(self, value):
        self.zoom = value / 100
        self.update()

    def set_aspect_ratio(self, ratio):
        self.aspect_ratio = ratio
        if ratio and not self.pixmap.isNull():
            width = self.pixmap.width()
            height = min(self.pixmap.height(), round(width / ratio))
            width = min(self.pixmap.width(), round(height * ratio))
            self.selection = QRect((self.pixmap.width() - width) // 2, (self.pixmap.height() - height) // 2, width, height)
        self.update()
        self.emit_crop()

    def rotate(self, degrees):
        if self.pixmap.isNull():
            return
        self.pixmap = self.processor.rotate(self.pixmap, degrees)
        self.reset_selection()

    def cropped_pixmap(self):
        return self.processor.crop(self.pixmap, self.selection)

    def emit_crop(self):
        crop = self.cropped_pixmap()
        if not crop.isNull():
            self.crop_changed.emit(crop)

    def image_rect(self):
        if self.pixmap.isNull():
            return QRect()
        scale = min(self.width() / self.pixmap.width(), self.height() / self.pixmap.height()) * self.zoom
        rendered_width = max(1, round(self.pixmap.width() * scale))
        rendered_height = max(1, round(self.pixmap.height() * scale))
        return QRect((self.width() - rendered_width) // 2, (self.height() - rendered_height) // 2, rendered_width, rendered_height)

    def point_to_image(self, point):
        rect = self.image_rect()
        if rect.isNull():
            return QPoint()
        x = round((point.x() - rect.x()) * self.pixmap.width() / rect.width())
        y = round((point.y() - rect.y()) * self.pixmap.height() / rect.height())
        return QPoint(max(0, min(x, self.pixmap.width())), max(0, min(y, self.pixmap.height())))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.image_rect().contains(event.position().toPoint()):
            self.drag_start = self.point_to_image(event.position().toPoint())
            self.selection = QRect(self.drag_start, self.drag_start)
            self.update()

    def mouseMoveEvent(self, event):
        if self.drag_start is not None and event.buttons() & Qt.MouseButton.LeftButton:
            end = self.point_to_image(event.position().toPoint())
            dx, dy = end.x() - self.drag_start.x(), end.y() - self.drag_start.y()
            if self.aspect_ratio and dx and dy:
                if abs(dx) / self.aspect_ratio > abs(dy):
                    dy = int(abs(dx) / self.aspect_ratio) * (1 if dy >= 0 else -1)
                else:
                    dx = int(abs(dy) * self.aspect_ratio) * (1 if dx >= 0 else -1)
                end = QPoint(
                    max(0, min(self.drag_start.x() + dx, self.pixmap.width())),
                    max(0, min(self.drag_start.y() + dy, self.pixmap.height())),
                )
            self.selection = QRect(self.drag_start, end).normalized()
            self.update()
            self.emit_crop()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start = None
            self.emit_crop()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            self.setProperty("drag_active", "true")
            self.refresh_style()
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self.setProperty("drag_active", "false")
        self.refresh_style()

    def dropEvent(self, event):
        self.setProperty("drag_active", "false")
        self.refresh_style()
        urls = event.mimeData().urls()
        if urls:
            self.file_dropped.emit(urls[0].toLocalFile())
            event.acceptProposedAction()

    def refresh_style(self):
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.pixmap.isNull():
            painter.setPen(QColor("#666666"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Drag and drop an image here\nor use Browse Image \n\nFiles Supported: png, jpeg, jpg, webp",
            )
            return
        image_rect = self.image_rect()
        painter.drawPixmap(image_rect, self.pixmap)
        if self.selection.isNull():
            return
        selection_rect = QRect(
            image_rect.x() + round(self.selection.x() * image_rect.width() / self.pixmap.width()),
            image_rect.y() + round(self.selection.y() * image_rect.height() / self.pixmap.height()),
            max(1, round(self.selection.width() * image_rect.width() / self.pixmap.width())),
            max(1, round(self.selection.height() * image_rect.height() / self.pixmap.height())),
        )
        painter.fillRect(image_rect, QColor(0, 0, 0, 110))
        painter.drawPixmap(selection_rect, self.pixmap, self.selection)
        painter.setPen(QPen(QColor("#0093ef"), 2))
        painter.drawRect(selection_rect)


class ImageCropperPage(QWidget):
    """The second toolkit feature: crop, preview, and save an image."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_path = None
        self.cropper = ImageCropperProcessor()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 15, 20, 20)
        header = QLabel("Image Cropper")
        header.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        header.setStyleSheet('font: 20pt "MV Boli"; color: black;')
        layout.addWidget(header)

        content = QHBoxLayout()
        self.canvas = CropCanvas(self.cropper)
        self.canvas.crop_changed.connect(self.update_preview)
        self.canvas.file_dropped.connect(self.load_image)
        content.addWidget(self.canvas, 2)

        controls = QFrame()
        controls.setObjectName("cropper_controls")
        controls.setMinimumWidth(245)
        controls.setStyleSheet(
            "#cropper_controls { border: 2px solid rgb(156, 156, 156); border-radius: 10px; background: white; }"
            "#cropper_controls QLabel { color: black; border: none; }"
            "#cropper_controls QPushButton, #cropper_controls QComboBox, #cropper_controls QSpinBox {"
            " min-height: 27px; color: #202020; background: #ffffff; border: 1px solid #ced4da; border-radius: 4px; padding: 3px 7px; }"
            "#cropper_controls QPushButton:hover, #cropper_controls QComboBox:hover { background: #eaf5fc; border-color: #0093ef; }"
            "#cropper_controls QComboBox::drop-down { border: none; width: 24px; }"
            "#cropper_controls QComboBox QAbstractItemView { color: #202020; background: #ffffff; selection-background-color: #0093ef; }"
            "#cropper_controls QSlider::groove:horizontal { height: 6px; background: #dce3e8; border-radius: 3px; }"
            "#cropper_controls QSlider::handle:horizontal { width: 14px; margin: -5px 0; background: #0093ef; border-radius: 7px; }"
        )
        control_layout = QVBoxLayout(controls)
        control_layout.setContentsMargins(15, 15, 15, 15)
        control_layout.setSpacing(6)
        # Pair these spacers to center the action controls, while the preview
        # remains at the bottom of the panel.
        control_layout.addStretch(1)

        self.browse_crop_button = QPushButton("BROWSE IMAGE")
        self.browse_crop_button.setStyleSheet("color: #0093ef; font-weight: 700;")
        self.browse_crop_button.clicked.connect(self.browse_image)
        control_layout.addWidget(self.browse_crop_button)
        control_layout.addWidget(QLabel("Crop ratio:"))
        self.aspect_combo = QComboBox()
        self.aspect_combo.addItems(["Freeform", "1:1 Square", "4:3", "3:2", "16:9", "Custom aspect ratio"])
        # Explicit local color avoids platform palette styles hiding the selected text.
        self.aspect_combo.setStyleSheet("color: #202020; background: white;")
        self.aspect_combo.currentTextChanged.connect(self.change_aspect_ratio)
        control_layout.addWidget(self.aspect_combo)

        self.custom_ratio_widget = QWidget()
        custom_row = QHBoxLayout(self.custom_ratio_widget)
        custom_row.setContentsMargins(0, 0, 0, 0)
        self.custom_width = QSpinBox(); self.custom_width.setRange(1, 999); self.custom_width.setValue(1)
        self.custom_height = QSpinBox(); self.custom_height.setRange(1, 999); self.custom_height.setValue(1)
        self.custom_width.setPrefix("W: ")
        self.custom_height.setPrefix("H: ")
        for control in (self.custom_width, self.custom_height):
            control.valueChanged.connect(self.apply_custom_ratio)
            custom_row.addWidget(control)
        self.custom_ratio_widget.setVisible(False)
        control_layout.addWidget(self.custom_ratio_widget)

        rotate_row = QHBoxLayout()
        left = QPushButton("Rotate ↺"); left.clicked.connect(lambda: self.canvas.rotate(-90))
        right = QPushButton("Rotate ↻"); right.clicked.connect(lambda: self.canvas.rotate(90))
        rotate_row.addWidget(left); rotate_row.addWidget(right)
        control_layout.addLayout(rotate_row)
        control_layout.addWidget(QLabel("Zoom"))
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 200); self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self.canvas.set_zoom)
        control_layout.addWidget(self.zoom_slider)

        self.reset_crop_button = QPushButton("RESET")
        self.reset_crop_button.clicked.connect(self.reset)
        control_layout.addWidget(self.reset_crop_button)
        self.save_crop_button = QPushButton("SAVE CROPPED IMAGE")
        self.save_crop_button.setStyleSheet("background-color: rgb(0, 147, 239); color: white; font: 900 10pt 'Segoe UI'; border-radius: 5px; padding: 8px;")
        self.save_crop_button.clicked.connect(self.save_crop)
        control_layout.addWidget(self.save_crop_button)
        control_layout.addStretch(1)
        control_layout.addWidget(QLabel("Live preview:"))
        self.preview = QLabel("No image selected")
        self.preview.setMinimumSize(190, 125)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setStyleSheet("border: 1px solid #ACACAC; border-radius: 4px; color: #d00000;")
        control_layout.addWidget(self.preview)
        content.addWidget(controls, 1)
        layout.addLayout(content, 1)

    def browse_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if path:
            self.load_image(path)

    def load_image(self, path):
        if self.canvas.load_image(path):
            self.current_path = path
        else:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Please drop a PNG, JPG, JPEG, or WebP image")

    def change_aspect_ratio(self, option):
        ratios = {"Freeform": None, "1:1 Square": 1, "4:3": 4 / 3, "3:2": 3 / 2, "16:9": 16 / 9}
        custom = option == "Custom aspect ratio"
        self.custom_ratio_widget.setVisible(custom)
        self.canvas.set_aspect_ratio(self.custom_width.value() / self.custom_height.value() if custom else ratios[option])

    def apply_custom_ratio(self):
        if self.aspect_combo.currentText() == "Custom aspect ratio":
            self.canvas.set_aspect_ratio(self.custom_width.value() / self.custom_height.value())

    def update_preview(self, pixmap):
        self.preview.setPixmap(pixmap.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        self.preview.setText("")

    def reset(self):
        self.zoom_slider.setValue(100)
        self.canvas.reset_image()

    def reset_for_next_image(self):
        """Restore the default cropper screen after a saved image."""
        self.current_path = None
        self.aspect_combo.setCurrentIndex(0)
        self.custom_ratio_widget.setVisible(False)
        self.zoom_slider.setValue(100)
        self.canvas.clear_image()
        self.preview.setPixmap(QPixmap())
        self.preview.setText("No image selected")

    def save_crop(self):
        crop = self.canvas.cropped_pixmap()
        if crop.isNull():
            self.preview.setText("Load and select an image first")
            return
        base = os.path.splitext(os.path.basename(self.current_path or "image"))[0]
        path, selected_filter = QFileDialog.getSaveFileName(self, "Save Cropped Image", f"{base}_cropped.png", "PNG Image (*.png);;JPEG Image (*.jpg *.jpeg);;WebP Image (*.webp)")
        if path:
            if not os.path.splitext(path)[1]:
                path += ".png" if "PNG" in selected_filter else ".jpg"
            if not self.cropper.save(crop, path):
                self.preview.setText("Unable to save cropped image")
            else:
                self.reset_for_next_image()

class MySideBar(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setWindowTitle("All In One - Toolkit")

        #initialize logic
        self.compressor = ImageProcessor()
        self.current_file_path = None

        # Reuse the next reserved sidebar entry for the second toolkit feature.
        # Keeping these aliases here makes the Designer-generated UI reusable.
        self.image_cropper_icon = self.app2_icon
        self.image_cropper_text_button = self.app2_text_button
        crop_icon = QIcon(os.path.join(os.path.dirname(__file__), "icons&images", "imageCrop.png"))
        self.image_cropper_icon.setIcon(crop_icon)
        self.image_cropper_text_button.setIcon(crop_icon)
        self.image_cropper_text_button.setText("Image Cropper")
        self.image_cropper_icon.setToolTip("Image Cropper")

        # Replace the temporary next-app page with the functional cropper page.
        self.stackedWidget.removeWidget(self.page_2)
        self.image_cropper_page = ImageCropperPage()
        self.stackedWidget.addWidget(self.image_cropper_page)

        # Sidebar Setup
        self.icons_name_widget.setHidden(True)      #icon and iconwithTEXT doesn't appear at the same time

        # Set the startup page to the Home Page (Index 0)
        self.stackedWidget.setCurrentIndex(0)


        # Ensure no sidebar buttons look "active" at startup
        self.image_compressor_icon.setChecked(False)
        self.image_compressor_text_button.setChecked(False)
        self.image_cropper_icon.setChecked(False)
        self.image_cropper_text_button.setChecked(False)

        #when buttons in the side bars are clicked
        self.image_compressor_icon.clicked.connect(self.switch_to_imageCompressorPage)
        self.image_compressor_text_button.clicked.connect(self.switch_to_imageCompressorPage)
        self.image_cropper_icon.clicked.connect(self.switch_to_imageCropperPage)
        self.image_cropper_text_button.clicked.connect(self.switch_to_imageCropperPage)

        #image compressor UI connections
        self.browse_button.clicked.connect(self.browse_files)
        self.compress_button.clicked.connect(self.run_compression)

        # Enable clicking on the App Name/app_logo to go Home
        self.app_name.installEventFilter(self)
        self.app_logo1.installEventFilter(self)
        self.app_logo2.installEventFilter(self)

        #enable drag and drop
        self.image_compressor_frame.installEventFilter(self)

        # This forces the input to only accept integers between 1 and 99999
        self.target_size_input.setValidator(QIntValidator(1, 99999))

        # Set a default value so the UI isn't empty
        self.target_size_input.setText("500")

    #Homepage Function
    def switch_to_home(self):
        # Go to Index 0 (Home Page)
        self.stackedWidget.setCurrentIndex(0)
        
        # Uncheck all sidebar buttons so it looks like we are "home"
        self.image_compressor_icon.setChecked(False)
        self.image_compressor_text_button.setChecked(False)
        self.image_cropper_icon.setChecked(False)
        self.image_cropper_text_button.setChecked(False)

    #for each app in we make, we need to make a function
    #1
    def switch_to_imageCompressorPage(self):
        self.stackedWidget.setCurrentIndex(1)

    #2
    def switch_to_imageCropperPage(self):
        self.stackedWidget.setCurrentWidget(self.image_cropper_page)

    def browse_files(self):
        file_filter = "Images (*.png *.jpg *.jpeg *.webp)"
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", file_filter)
        if file_path:
            self.process_selected_file(file_path)

    def eventFilter(self, source, event):
        if event.type() == QEvent.Type.MouseButtonRelease:
                if source == self.app_name or source == self.app_logo1 or source == self.app_logo2:
                    self.switch_to_home()
                    return True
                
        if source == self.image_compressor_frame:

            # 1. User drags file INTO the frame area
            if event.type() == QEvent.Type.DragEnter:
                mime_data = event.mimeData()
                if mime_data.hasUrls():
                    # Activate the dashed blue border
                    self.image_compressor_frame.setProperty("drag_active", "true")
                    self.refresh_style(self.image_compressor_frame)
                    event.acceptProposedAction()
                return True

            # 2. User drags file OUT of the frame area (without dropping)
            if event.type() == QEvent.Type.DragLeave:
                # Back to normal grey border
                self.image_compressor_frame.setProperty("drag_active", "false")
                self.refresh_style(self.image_compressor_frame)
                return True

            # 3. User drops the file
            if event.type() == QEvent.Type.Drop:
                # Reset border immediately
                self.image_compressor_frame.setProperty("drag_active", "false")
                self.refresh_style(self.image_compressor_frame)

                mime_data = event.mimeData()
                if mime_data.hasUrls():
                    file_path = mime_data.urls()[0].toLocalFile()
                    self.process_selected_file(file_path)
                return True
        return super().eventFilter(source, event)

    def refresh_style(self, widget):
        """Helper function to force Qt to re-read the stylesheet"""
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()


    def process_selected_file(self, file_path):
        if self.compressor.is_valid(file_path):
            self.current_file_path = file_path

            # 1. Load the image into a Pixmap
            pixmap = QPixmap(file_path)
            scaled_pixmap = pixmap.scaled(
                self.image_preview_label.size(), 
                Qt.AspectRatioMode.KeepAspectRatio, 
                Qt.TransformationMode.SmoothTransformation
            )
            self.image_preview_label.setPixmap(scaled_pixmap)
            
            self.image_preview_label.setText("") 
            self.image_preview_label.setStyleSheet("color: black; border: 1px solid #ACACAC;")
        else:
            # Error handling...
            self.image_preview_label.setText("Invalid File Selected")

    def run_compression(self):
        if not self.current_file_path:
            self.image_preview_label.setText("Please select a file first!")
            return

        # 2. Get the target size from the QLineEdit
        try:
            target_kb = int(self.target_size_input.text())
        except ValueError:
            self.image_preview_label.setText("Invalid target size!")
            return

        # 3. Ask user where to save
        base_name = os.path.basename(self.current_file_path)
        name, ext = os.path.splitext(base_name)
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Compressed Image", f"{name}_compressed.jpg", "*.jpg")

        if save_path:
            # 4. Call the new logic
            success, final_kb = self.compressor.compress_to_size(self.current_file_path, save_path, target_kb)
            
            if success:
                self.image_preview_label.setText(f"Success!\nFinal Size: {final_kb} KB")
            else:
                self.image_preview_label.setText("Compression Failed")
