"""Casos de uso do documento de texto: novo, abrir, salvar e salvar como."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from domain.interfaces.document_repository import (
    DocumentFormatError,
    DocumentRepository,
    DocumentSaveError,
)
from domain.models.document import Document, htmlSuffixes


class DocumentController(QObject):
    document_loaded = Signal(object)    # Document
    document_saved = Signal(str)        # caminho salvo
    operation_failed = Signal(str)      # mensagem para o usuário

    def __init__(self, repository: DocumentRepository, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.currentDocument = Document()

    @property
    def document(self) -> Document:
        return self.currentDocument

    def new_document(self) -> Document:
        self.currentDocument = Document()
        self.document_loaded.emit(self.currentDocument)
        return self.currentDocument

    def open_document(self, path: Path | str) -> Document | None:
        try:
            loadedDocument = self.repository.load(Path(path))
        except FileNotFoundError:
            self.operation_failed.emit(f"Arquivo não encontrado: {Path(path).name}")
            return None
        except (OSError, DocumentFormatError) as error:
            self.operation_failed.emit(str(error))
            return None
        self.currentDocument = loadedDocument
        self.document_loaded.emit(loadedDocument)
        return loadedDocument

    def save_document(self, document: Document) -> Path | None:
        """Salva no caminho atual. Sem caminho, a interface deve usar save_document_as."""
        if document.path is None:
            self.operation_failed.emit("O documento ainda não tem um local. Use 'Salvar como'.")
            return None
        return self.write(document, document.path)

    def save_document_as(self, document: Document, path: Path | str) -> Path | None:
        targetPath = Path(path)
        if not document.is_plain_text and targetPath.suffix.lower() not in htmlSuffixes:
            targetPath = targetPath.with_name(targetPath.name + ".html")
        elif document.is_plain_text and not targetPath.suffix:
            targetPath = targetPath.with_suffix(".txt")
        return self.write(document, targetPath)

    def mark_modified(self, document: Document) -> None:
        document.is_modified = True

    def write(self, document: Document, path: Path) -> Path | None:
        try:
            savedPath = self.repository.save(document, path)
        except DocumentSaveError as error:
            # Falha ao salvar mantém is_modified=True, conforme a especificação.
            self.operation_failed.emit(str(error))
            return None
        document.path = savedPath
        document.is_modified = False
        self.document_saved.emit(str(savedPath))
        return savedPath
