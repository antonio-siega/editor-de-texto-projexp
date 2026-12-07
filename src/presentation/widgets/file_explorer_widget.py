"""Explorador lateral da pasta de trabalho, no estilo dos editores de código.

Não abre arquivos: emite pdf_open_requested(path) para PDFs e
document_open_requested(path) para os demais; quem integra decide o que fazer.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QDir, QFileInfo, QModelIndex, QPersistentModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QAbstractFileIconProvider, QIcon
from PySide6.QtWidgets import (
    QFileDialog,
    QFileSystemModel,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QToolButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from presentation.themes.file_icons import file_icon, folder_icon
from presentation.themes.icons import themed_icon


class ExplorerIconProvider(QAbstractFileIconProvider):
    """Ícones coloridos por tipo de arquivo e nome de pasta, no lugar dos ícones do sistema."""

    def icon(self, info) -> QIcon:
        if not isinstance(info, QFileInfo):
            return folder_icon("", False)
        if info.isDir():
            return folder_icon(info.fileName(), False)
        return file_icon(f".{info.suffix()}")


class ExplorerFileModel(QFileSystemModel):
    """Mostra a pasta aberta com o ícone de pasta aberta, como nos editores de código."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.expandedIndexes: set[QPersistentModelIndex] = set()

    def set_expanded(self, index: QModelIndex, isExpanded: bool) -> None:
        persistentIndex = QPersistentModelIndex(index)
        if isExpanded:
            self.expandedIndexes.add(persistentIndex)
        else:
            self.expandedIndexes.discard(persistentIndex)
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.DecorationRole])

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DecorationRole and index.column() == 0 and self.isDir(index):
            return folder_icon(self.fileName(index), QPersistentModelIndex(index) in self.expandedIndexes)
        return super().data(index, role)


class FileExplorerWidget(QWidget):
    pdf_open_requested = Signal(str)
    document_open_requested = Signal(str)
    workspace_change_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("fileExplorer")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setMinimumWidth(180)
        self.workspace: Path | None = None

        titleLabel = QLabel("EXPLORADOR")
        titleLabel.setObjectName("sideBarTitle")
        self.openFolderButton = self.create_header_button("folder-open", "Abrir pasta...", self.choose_workspace)
        self.collapseButton = self.create_header_button("collapse", "Recolher pastas", self.collapse_all)
        headerLayout = QHBoxLayout()
        headerLayout.setContentsMargins(0, 0, 8, 0)
        headerLayout.setSpacing(2)
        headerLayout.addWidget(titleLabel, 1)
        headerLayout.addWidget(self.openFolderButton)
        headerLayout.addWidget(self.collapseButton)

        self.workspaceLabel = QLabel("")
        self.workspaceLabel.setObjectName("workspaceTitle")

        # Estado inicial, sem pasta: mensagem e botão de destaque.
        self.emptyLabel = QLabel("Nenhuma pasta aberta.")
        self.emptyLabel.setObjectName("explorerInfo")
        self.emptyLabel.setWordWrap(True)
        self.chooseButton = QPushButton("Abrir pasta")
        self.chooseButton.setObjectName("primaryButton")
        self.chooseButton.clicked.connect(self.choose_workspace)
        emptyLayout = QVBoxLayout()
        emptyLayout.setContentsMargins(10, 0, 10, 0)
        emptyLayout.addWidget(self.emptyLabel)
        emptyLayout.addWidget(self.chooseButton)
        emptyLayout.addStretch(1)
        self.emptyState = QWidget()
        self.emptyState.setLayout(emptyLayout)

        self.searchEdit = QLineEdit()
        self.searchEdit.setObjectName("explorerFilter")
        self.searchEdit.setPlaceholderText("Filtrar arquivos por nome")
        self.searchEdit.setClearButtonEnabled(True)
        self.searchEdit.textChanged.connect(self.apply_name_filter)

        # QFileSystemModel lista e acompanha mudanças na pasta sozinho.
        self.fileModel = ExplorerFileModel(self)
        self.fileModel.setIconProvider(ExplorerIconProvider())
        self.fileModel.setReadOnly(True)
        self.fileModel.setNameFilterDisables(False)
        self.fileModel.setFilter(QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot | QDir.Filter.Hidden)

        self.treeView = QTreeView()
        self.treeView.setObjectName("explorerTree")
        self.treeView.setModel(self.fileModel)
        self.treeView.setHeaderHidden(True)
        for hiddenColumn in (1, 2, 3):
            self.treeView.hideColumn(hiddenColumn)
        self.treeView.setIndentation(12)
        self.treeView.setIconSize(QSize(16, 16))
        self.treeView.setUniformRowHeights(True)
        self.treeView.setSortingEnabled(True)
        self.treeView.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.treeView.setExpandsOnDoubleClick(False)
        self.treeView.clicked.connect(self.on_item_clicked)
        self.treeView.expanded.connect(lambda index: self.fileModel.set_expanded(index, True))
        self.treeView.collapsed.connect(lambda index: self.fileModel.set_expanded(index, False))
        self.treeView.activated.connect(self.on_item_activated)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(headerLayout)
        layout.addWidget(self.workspaceLabel)
        layout.addWidget(self.searchEdit)
        layout.addWidget(self.emptyState)
        layout.addWidget(self.treeView, 1)
        self.show_workspace_controls(False)

    def create_header_button(self, iconName: str, toolTip: str, slot) -> QToolButton:
        button = QToolButton()
        button.setObjectName("sideBarAction")
        button.setIcon(themed_icon(iconName))
        button.setIconSize(QSize(16, 16))
        button.setToolTip(toolTip)
        button.clicked.connect(slot)
        return button

    def show_workspace_controls(self, hasWorkspace: bool) -> None:
        self.workspaceLabel.setVisible(hasWorkspace)
        self.searchEdit.setVisible(hasWorkspace)
        self.treeView.setVisible(hasWorkspace)
        self.collapseButton.setVisible(hasWorkspace)
        self.emptyState.setVisible(not hasWorkspace)

    def choose_workspace(self) -> None:
        startDir = str(self.workspace) if self.workspace else str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "Abrir pasta", startDir)
        if folder:
            self.workspace_change_requested.emit(folder)

    def set_workspace(self, folder: Path | str) -> None:
        """Mostra a pasta já validada pelo AppController."""
        self.workspace = Path(folder)
        rootIndex = self.fileModel.setRootPath(str(self.workspace))
        self.treeView.setRootIndex(rootIndex)
        self.workspaceLabel.setText(self.workspace.name.upper() or str(self.workspace))
        self.workspaceLabel.setToolTip(str(self.workspace))
        self.show_workspace_controls(True)

    def collapse_all(self) -> None:
        self.treeView.collapseAll()
        self.fileModel.expandedIndexes.clear()
        self.treeView.viewport().update()

    def apply_name_filter(self, text: str) -> None:
        # O filtro vale só para arquivos: as pastas continuam visíveis para navegação.
        text = text.strip()
        self.fileModel.setNameFilters([f"*{text}*"] if text else [])

    def on_item_clicked(self, index: QModelIndex) -> None:
        # Um clique abre ou fecha a pasta, como nos editores de código.
        if index.isValid() and self.fileModel.isDir(index):
            self.treeView.setExpanded(index, not self.treeView.isExpanded(index))

    def on_item_activated(self, index: QModelIndex) -> None:
        if not index.isValid() or self.fileModel.isDir(index):
            return
        path = self.fileModel.filePath(index)
        if path.lower().endswith(".pdf"):
            self.pdf_open_requested.emit(path)
        else:
            self.document_open_requested.emit(path)
