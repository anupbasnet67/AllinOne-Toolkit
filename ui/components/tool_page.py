"""Base class for every tool page (DESIGN.md §6 template)."""

import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QStackedLayout, QVBoxLayout, QWidget

from .basics import card, label
from .controls import Inspector, Toast


class ToolPage(QWidget):
    """Title + subtitle, a workspace card (left) and an inspector (right).

    Subclasses set the class attributes below and fill `self.workspace_stack`
    and `self.inspector`. The shell reads the attributes to build the sidebar,
    the home cards and keyboard shortcuts.
    """

    name = "Tool"
    subtitle = ""
    description = ""
    icon_name = "image"
    illustration = None  # file name in icons&images/, shown on the home card

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 24, 32, 32)
        root.setSpacing(0)
        root.addWidget(label(self.name, "title"))
        root.addSpacing(4)
        root.addWidget(label(self.subtitle, "subtitle", word_wrap=True))
        root.addSpacing(24)

        body = QHBoxLayout()
        body.setSpacing(16)
        workspace = card()
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(16, 16, 16, 16)
        holder = QWidget()
        self.workspace_stack = QStackedLayout(holder)
        workspace_layout.addWidget(holder)
        body.addWidget(workspace, 1)
        self.inspector = Inspector()
        body.addWidget(self.inspector)
        root.addLayout(body, 1)

        self.toast = Toast(self)

    # Shortcut hooks (Ctrl+O / Ctrl+S / Ctrl+R) — override in subclasses.
    def open_file(self):
        pass

    def primary_action(self):
        pass

    def reset(self):
        pass

    def notify_saved(self, path, message="", open_file=False):
        """Success toast with an action that opens the saved file (or its folder)."""
        target = path if open_file else os.path.dirname(path)
        self.toast.show_toast(
            "success", f"Saved {os.path.basename(path)}", message,
            "Open file" if open_file else "Open folder",
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(target)),
        )
