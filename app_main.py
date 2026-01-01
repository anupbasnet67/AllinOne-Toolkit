from ui_all_in_one import Ui_MainWindow
from PySide6.QtWidgets import QApplication, QMainWindow, QPushButton, QFileDialog
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPixmap, QIntValidator
from apps.image_compressor.compressor_logic import ImageProcessor
import os

class MySideBar(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setWindowTitle("All In One - Toolkit")

        #initialize logic
        self.compressor = ImageProcessor()
        self.current_file_path = None

        # Sidebar Setup
        self.icons_name_widget.setHidden(True)      #icon and iconwithTEXT doesn't appear at the same time

        # Set the startup page to the Home Page (Index 0)
        self.stackedWidget.setCurrentIndex(0)


        # Ensure no sidebar buttons look "active" at startup
        self.image_compressor_icon.setChecked(False)
        self.image_compressor_text_button.setChecked(False)

        #when buttons in the side bars are clicked
        self.image_compressor_icon.clicked.connect(self.switch_to_imageCompressorPage)
        self.image_compressor_text_button.clicked.connect(self.switch_to_imageCompressorPage)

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

    #for each app in we make, we need to make a function
    #1
    def switch_to_imageCompressorPage(self):
        self.stackedWidget.setCurrentIndex(1)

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