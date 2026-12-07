"""Barra de atividades vertical, à esquerda, como nos editores de código.

Usa as ações já existentes na janela; as do grupo inferior ficam no pé da barra.
"""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QSizePolicy, QToolBar, QWidget

activityIconSize = 24


class ToolbarWidget(QToolBar):
    def __init__(self, topActions: list[QAction], bottomActions: list[QAction], parent: QWidget | None = None) -> None:
        super().__init__("Atividades", parent)
        self.setObjectName("activityBar")
        self.setOrientation(Qt.Orientation.Vertical)
        self.setMovable(False)
        self.setFloatable(False)
        self.setIconSize(QSize(activityIconSize, activityIconSize))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        # Sem menu de contexto: a barra é fixa, como no VS Code.
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
        self.toggleViewAction().setVisible(False)

        self.addActions(topActions)
        spacer = QWidget(self)
        spacer.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self.addWidget(spacer)
        self.addActions(bottomActions)
