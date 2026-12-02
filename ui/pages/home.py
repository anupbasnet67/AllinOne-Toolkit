"""Home page: greeting + a grid of tool cards (DESIGN.md §8.1)."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from ui.assets import icon_pixmap, image_path
from ui.components import ToolCard, label


def tool_illustration(tool, size=30):
    if tool.illustration:
        pixmap = QPixmap(image_path(tool.illustration))
        if not pixmap.isNull():
            return pixmap.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
    return icon_pixmap(tool.icon_name, "accent", 26)


class HomePage(QWidget):
    open_tool = Signal(int)
    COLUMNS = 3

    def __init__(self, tools, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 32, 32, 32)
        root.setSpacing(0)
        root.addWidget(label("Welcome back", "display"))
        root.addSpacing(4)
        root.addWidget(label("Pick a tool to get started.", "subtitle"))
        root.addSpacing(32)
        root.addWidget(label("Your tools", "section"))
        root.addSpacing(12)

        grid = QGridLayout()
        grid.setSpacing(16)
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        for index, tool in enumerate(tools):
            tool_card = ToolCard(tool.name, tool.description, tool_illustration(tool))
            tool_card.clicked.connect(lambda i=index: self.open_tool.emit(i))
            grid.addWidget(tool_card, index // self.COLUMNS, index % self.COLUMNS)
        for column in range(self.COLUMNS):
            grid.setColumnStretch(column, 1)  # equal-width cards regardless of their text
        root.addLayout(grid)
        root.addStretch(1)
