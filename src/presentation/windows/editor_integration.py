"""Conecta o editor de texto, o DocumentController e a janela principal."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from application.document_controller import DocumentController
from domain.code_syntax import language_for_path
from infrastructure.persistence.html_document_repository import HtmlDocumentRepository
from infrastructure.spellcheck.spylls_service import NullSpellChecker
from presentation.widgets.editor_widget import EditorWidget

openFilter = "Documentos (*.html *.htm *.txt *.md);;Todos os arquivos (*)"
htmlSaveFilter = "Documentos HTML (*.html *.htm)"
textSaveFilter = "Texto (*.txt *.md);;Todos os arquivos (*)"


class EditorIntegration:
    """Segue o mesmo padrão da PdfIntegration: a MainWindow não conhece o editor."""

    def __init__(self, window, spellChecker=None, documentRepository=None) -> None:
        self.window = window
        self.spellChecker = spellChecker or NullSpellChecker()
        self.controller = DocumentController(documentRepository or HtmlDocumentRepository())
        self.editor = EditorWidget(self.spellChecker)

        # Substitui o painel provisório pelo editor real.
        self.window.set_editor_widget(self.editor)

        self.connect_signals()
        self.window.add_close_validator(self.confirm_changes)
        self.update_title()

    def connect_signals(self) -> None:
        self.window.newAction.triggered.connect(self.new_document)
        self.window.openAction.triggered.connect(self.open_document_dialog)
        self.window.saveAction.triggered.connect(self.save)
        self.window.saveAsAction.triggered.connect(self.save_as)

        self.editor.document_modified.connect(self.on_modified)
        self.editor.save_requested.connect(self.save)

        self.controller.document_loaded.connect(self.on_document_loaded)
        self.controller.document_saved.connect(self.on_document_saved)
        self.controller.operation_failed.connect(self.show_error)

    # ---------- ações ----------

    def new_document(self) -> None:
        if self.confirm_changes():
            self.controller.new_document()

    def open_document_dialog(self) -> None:
        if not self.confirm_changes():
            return
        currentPath = self.controller.document.path
        startDir = str(currentPath.parent) if currentPath else ""
        path, _ = QFileDialog.getOpenFileName(self.window, "Abrir documento", startDir, openFilter)
        if path:
            self.controller.open_document(Path(path))

    def open_document(self, path: Path | str) -> bool:
        """Abre um documento direto pelo caminho (sem diálogo)."""
        if not self.confirm_changes():
            return False
        return self.controller.open_document(Path(path)) is not None

    def save(self) -> bool:
        document = self.sync_document()
        if document.path is None:
            return self.save_as()
        return self.controller.save_document(document) is not None

    def save_as(self) -> bool:
        document = self.sync_document()
        suggestedPath = str(document.path) if document.path else f"{document.title}.html"
        saveFilter = textSaveFilter if document.is_plain_text else htmlSaveFilter
        path, _ = QFileDialog.getSaveFileName(self.window, "Salvar documento como", suggestedPath, saveFilter)
        if not path:
            return False
        return self.controller.save_document_as(document, Path(path)) is not None

    def confirm_changes(self) -> bool:
        """Pergunta se quer salvar alterações. Retorna False se o usuário cancelar."""
        if not self.editor.is_modified():
            return True
        choice = QMessageBox.question(
            self.window,
            "Alterações não salvas",
            f"Deseja salvar as alterações em \u201c{self.controller.document.title}\u201d?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if choice == QMessageBox.StandardButton.Save:
            return self.save()
        return choice == QMessageBox.StandardButton.Discard

    # ---------- respostas do controlador ----------

    def sync_document(self):
        """Copia o conteúdo do editor para o modelo antes de salvar."""
        document = self.controller.document
        document.html_content = self.editor.get_plain_text() if document.is_plain_text else self.editor.get_html()
        document.is_modified = self.editor.is_modified()
        return document

    def on_document_loaded(self, document) -> None:
        if document.is_plain_text:
            self.editor.set_plain_text(document.html_content, language_for_path(document.path))
        else:
            self.editor.set_html(document.html_content)
        self.update_title()

    def on_document_saved(self, path: str) -> None:
        self.editor.set_modified(False)
        if self.controller.document.is_plain_text:
            # "Salvar como" com outra extensão troca as cores de sintaxe.
            self.editor.set_language(language_for_path(Path(path)))
        self.update_title()
        self.window.statusBar().showMessage(f"Documento salvo: {Path(path).name}", 4000)

    def on_modified(self, modified: bool) -> None:
        if modified:
            self.controller.mark_modified(self.controller.document)
        self.update_title()

    def update_title(self) -> None:
        title, isModified = self.controller.document.title, self.editor.is_modified()
        self.window.update_window_title(title, isModified)
        self.editor.set_document_title(title, isModified)

    def show_error(self, message: str) -> None:
        QMessageBox.warning(self.window, "Editor de texto", message)
