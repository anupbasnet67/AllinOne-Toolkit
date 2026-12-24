"""App shell: sidebar + top bar + stacked pages, generated from the tool registry (DESIGN.md §5)."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from ui.assets import icon, image_path
from ui.components import button, label
from ui.pages.compressor import CompressorPage
from ui.pages.cropper import CropperPage
from ui.pages.home import HomePage
from ui.pages.images_to_pdf import ImagesToPdfPage
from ui.pages.pdf_filler import PdfFillerPage
from ui.pages.pdf_toolkit import PdfToolkitPage
from ui.theme import repolish

# Register tools here; sidebar, home cards and shortcuts are generated from this list.
TOOLS = [ImagesToPdfPage, PdfToolkitPage, PdfFillerPage, CompressorPage, CropperPage]


class Sidebar(QFrame):
    EXPANDED, COLLAPSED = 232, 64

    def __init__(self, tools, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(self.EXPANDED)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 16)
        layout.setSpacing(4)

        self.brand = QPushButton("  All in One")
        self.brand.setObjectName("Brand")
        self.brand.setIcon(QIcon(image_path("allinonelogo.png")))
        self.brand.setIconSize(QSize(30, 30))
        self.brand.setCursor(Qt.CursorShape.PointingHandCursor)
        self.brand.setToolTip("Home")
        layout.addWidget(self.brand)
        layout.addSpacing(12)

        self.group = QButtonGroup(self)
        self.items = []
        self.home_item = self._item("Home", "home", 0, layout)
        layout.addSpacing(12)
        self.overline = label("TOOLS", "overline")
        font = self.overline.font()
        font.setLetterSpacing(font.SpacingType.AbsoluteSpacing, 0.6)
        self.overline.setFont(font)
        self.overline.setContentsMargins(12, 0, 0, 4)
        layout.addWidget(self.overline)
        for index, tool in enumerate(tools, start=1):
            self._item(tool.name, tool.icon_name, index, layout)
        layout.addStretch(1)
        self.collapsed = False

    def _item(self, text, icon_name, index, layout):
        item = QPushButton("  " + text)
        item.setObjectName("SidebarItem")
        item.setCheckable(True)
        item.setIcon(icon(icon_name, "text.secondary", "accent"))
        item.setIconSize(QSize(20, 20))
        item.setCursor(Qt.CursorShape.PointingHandCursor)
        item.setToolTip(text)
        item.setProperty("label", text)
        self.group.addButton(item, index)
        layout.addWidget(item)
        self.items.append(item)
        return item

    def set_collapsed(self, collapsed):
        self.collapsed = collapsed
        self.setFixedWidth(self.COLLAPSED if collapsed else self.EXPANDED)
        self.overline.setVisible(not collapsed)
        self.brand.setText("" if collapsed else "  All in One")
        for widget in [self.brand, *self.items]:
            widget.setProperty("collapsed", collapsed)
            if widget is not self.brand:
                widget.setText("" if collapsed else "  " + widget.property("label"))
            repolish(widget)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("All in One — Toolkit")
        self.setWindowIcon(QIcon(image_path("allinonelogo.png")))
        self.resize(1180, 760)
        self.setMinimumSize(960, 640)

        root = QWidget()
        root.setObjectName("Root")
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self.tools = [tool() for tool in TOOLS]
        self.sidebar = Sidebar(TOOLS)
        row.addWidget(self.sidebar)

        right = QVBoxLayout()
        right.setSpacing(0)
        top = QFrame()
        top.setObjectName("TopBar")
        top.setFixedHeight(56)
        top_row = QHBoxLayout(top)
        top_row.setContentsMargins(16, 0, 24, 0)
        top_row.setSpacing(12)
        menu = button("", "icon", "menu", "Toggle sidebar (Ctrl+B)")
        menu.clicked.connect(self.toggle_sidebar)
        top_row.addWidget(menu)
        self.page_title = label("Home", "section")
        top_row.addWidget(self.page_title, 1)
        right.addWidget(top)

        self.stack = QStackedWidget()
        self.home = HomePage(TOOLS)
        self.home.open_tool.connect(lambda i: self.show_page(i + 1))
        self.stack.addWidget(self.home)
        for page in self.tools:
            self.stack.addWidget(page)
        right.addWidget(self.stack, 1)
        row.addLayout(right, 1)
        self.setCentralWidget(root)

        self.sidebar.group.idClicked.connect(self.show_page)
        self.sidebar.brand.clicked.connect(lambda: self.show_page(0))

        shortcuts = {
            "Ctrl+O": lambda: self._call("open_file"),
            "Ctrl+S": lambda: self._call("primary_action"),
            "Ctrl+R": lambda: self._call("reset"),
            "Ctrl+B": self.toggle_sidebar,
        }
        for index in range(min(len(self.tools), 9)):
            shortcuts[f"Ctrl+{index + 1}"] = lambda i=index + 1: self.show_page(i)
        for keys, handler in shortcuts.items():
            QShortcut(QKeySequence(keys), self, handler)

        self.show_page(0)

    def show_page(self, index):
        self.stack.setCurrentIndex(index)
        self.sidebar.group.button(index).setChecked(True)
        self.page_title.setText("Home" if index == 0 else self.tools[index - 1].name)

    def toggle_sidebar(self):
        self.sidebar.set_collapsed(not self.sidebar.collapsed)

    def _call(self, method):
        page = self.stack.currentWidget()
        if hasattr(page, method):
            getattr(page, method)()
