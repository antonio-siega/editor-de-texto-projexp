"""Leitura e gravação de documentos em HTML (UTF-8)."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from domain.interfaces.document_repository import DocumentFormatError, DocumentSaveError
from domain.models.document import Document


class HtmlDocumentRepository:
    def load(self, path: Path) -> Document:
        filePath = Path(path)
        try:
            htmlContent = filePath.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise DocumentFormatError(
                f"O arquivo {filePath.name} não está em UTF-8 e não pôde ser aberto."
            ) from error
        return Document(path=filePath, html_content=htmlContent)

    def save(self, document: Document, path: Path) -> Path:
        filePath = Path(path)
        # Grava em arquivo temporário e substitui o original para evitar corrupção.
        temporaryName = None
        try:
            filePath.parent.mkdir(parents=True, exist_ok=True)
            fileDescriptor, temporaryName = tempfile.mkstemp(
                dir=filePath.parent, prefix=f".{filePath.name}.", suffix=".tmp"
            )
            with os.fdopen(fileDescriptor, "w", encoding=document.encoding, newline="") as file:
                file.write(document.html_content)
            os.replace(temporaryName, filePath)
        except OSError as error:
            if temporaryName and os.path.exists(temporaryName):
                os.remove(temporaryName)
            raise DocumentSaveError(f"Não foi possível salvar {filePath.name}: {error}") from error
        return filePath

    def exists(self, path: Path) -> bool:
        return Path(path).is_file()
