"""Explorador lateral: mostra os PDFs da pasta de trabalho.

Não abre PDFs: emite pdf_open_requested(path) e quem integra decide o que fazer.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QDir, QModelIndex, Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFileSystemModel,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)


class FileExplorerWidget(QWidget):
    pdf_open_requested = Signal(str)
    workspace_change_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("fileExplorer")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumWidth(180)
        self.workspace: Path | None = None

        self.titleLabel = QLabel("ARQUIVOS")
        self.titleLabel.setObjectName("explorerTitle")
        self.pathLabel = QLabel("Nenhuma pasta selecionada")
        self.pathLabel.setObjectName("explorerInfo")
        self.pathLabel.setWordWrap(True)

        self.chooseButton = QPushButton("Escolher pasta...")
        self.chooseButton.clicked.connect(self.choose_workspace)

        self.searchEdit = QLineEdit()
        self.searchEdit.setPlaceholderText("Filtrar por nome...")
        self.searchEdit.setClearButtonEnabled(True)
        self.searchEdit.textChanged.connect(self.apply_name_filter)

        # QFileSystemModel lista e acompanha mudanças na pasta sozinho.
        self.fileModel = QFileSystemModel(self)
        self.fileModel.setReadOnly(True)
        self.fileModel.setNameFilterDisables(False)
        self.fileModel.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot)
        self.apply_name_filter("")

        self.treeView = QTreeView()
        self.treeView.setObjectName("explorerTree")
        self.treeView.setModel(self.fileModel)
        self.treeView.setHeaderHidden(True)
        for hiddenColumn in (1, 2, 3):
            self.treeView.hideColumn(hiddenColumn)
        self.treeView.setSortingEnabled(True)
        self.treeView.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.treeView.activated.connect(self.on_item_activated)
        self.treeView.setVisible(False)

        self.countLabel = QLabel("")
        self.countLabel.setObjectName("explorerInfo")

        controlsLayout = QVBoxLayout()
        controlsLayout.setContentsMargins(8, 0, 8, 4)
        controlsLayout.setSpacing(4)
        controlsLayout.addWidget(self.chooseButton)
        controlsLayout.addWidget(self.searchEdit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.titleLabel)
        layout.addWidget(self.pathLabel)
        layout.addLayout(controlsLayout)
        layout.addWidget(self.treeView, 1)
        layout.addWidget(self.countLabel)

    def choose_workspace(self) -> None:
        startDir = str(self.workspace) if self.workspace else str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Escolher pasta de trabalho", startDir)
        if folder:
            self.workspace_change_requested.emit(folder)

    def set_workspace(self, folder: Path | str, pdfCount: int) -> None:
        """Mostra a pasta já validada pelo AppController."""
        self.workspace = Path(folder)
        rootIndex = self.fileModel.setRootPath(str(self.workspace))
        self.treeView.setRootIndex(rootIndex)
        self.treeView.setVisible(True)
        self.pathLabel.setText(str(self.workspace))
        self.pathLabel.setToolTip(str(self.workspace))
        self.set_pdf_count(pdfCount)

    def set_pdf_count(self, pdfCount: int) -> None:
        self.countLabel.setText(f"{pdfCount} PDF" + ("" if pdfCount == 1 else "s") + " nesta pasta")

    def apply_name_filter(self, text: str) -> None:
        namePart = f"*{text.strip()}*" if text.strip() else "*"
        self.fileModel.setNameFilters([f"{namePart}.pdf"])

    def on_item_activated(self, index: QModelIndex) -> None:
        if index.isValid() and not self.fileModel.isDir(index):
            self.pdf_open_requested.emit(self.fileModel.filePath(index))
