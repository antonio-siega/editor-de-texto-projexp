"""Barra de ferramentas principal, montada com as ações já existentes na janela."""
from __future__ import annotations

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QToolBar, QWidget


class ToolbarWidget(QToolBar):
    def __init__(self, groups: list[list[QAction]], parent: QWidget | None = None) -> None:
        super().__init__("Principal", parent)
        self.setObjectName("mainToolbar")
        self.setMovable(False)
        for groupIndex, actions in enumerate(groups):
            if groupIndex:
                self.addSeparator()
            for action in actions:
                self.addAction(action)
