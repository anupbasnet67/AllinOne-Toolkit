from PySide6.QtWidgets import QApplication
import sys
from app_main import MySideBar

#image compression
from apps.image_compressor.compressor_logic import ImageProcessor

app = QApplication(sys.argv)

window = MySideBar()

window.show()
app.exec()