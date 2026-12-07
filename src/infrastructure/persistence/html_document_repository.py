"""Leitura e gravação de documentos em HTML ou texto simples (UTF-8)."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from domain.interfaces.document_repository import DocumentFormatError, DocumentSaveError
from domain.models.document import Document, format_for_path

# Evita travar a interface ao ativar por engano um arquivo enorme.
maxFileSize = 20 * 1024 * 1024


class HtmlDocumentRepository:
    def load(self, path: Path) -> Document:
        filePath = Path(path)
        if filePath.stat().st_size > maxFileSize:
            raise DocumentFormatError(f"O arquivo {filePath.name} é grande demais para o editor (limite de 20 MB).")
        rawContent = filePath.read_bytes()
        if b"\x00" in rawContent[:8192]:
            raise DocumentFormatError(f"{filePath.name} não é um arquivo de texto.")
        try:
            # utf-8-sig remove a marca BOM que o Bloco de Notas às vezes grava.
            content = rawContent.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise DocumentFormatError(
                f"O arquivo {filePath.name} não está em UTF-8 e não pôde ser aberto."
            ) from error
        return Document(path=filePath, html_content=content, content_format=format_for_path(filePath))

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
