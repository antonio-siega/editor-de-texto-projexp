"""Contrato de persistência dos documentos de texto."""
from __future__ import annotations

from pathlib import Path
from typing import Protocol

from domain.models.document import Document


class DocumentFormatError(Exception):
    """O arquivo existe, mas não pôde ser lido como documento."""


class DocumentSaveError(Exception):
    """O documento não pôde ser gravado."""


class DocumentRepository(Protocol):
    def load(self, path: Path) -> Document:
        """Lê o arquivo. Lança FileNotFoundError, OSError ou DocumentFormatError."""
        ...

    def save(self, document: Document, path: Path) -> Path:
        """Grava o documento e devolve o caminho salvo. Lança DocumentSaveError."""
        ...

    def exists(self, path: Path) -> bool:
        ...
