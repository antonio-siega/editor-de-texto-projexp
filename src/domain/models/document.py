"""Modelo do documento de texto editado no aplicativo."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path

untitledTitle = "Sem título"
# Extensões abertas com formatação; os demais arquivos de texto abrem como texto simples.
htmlSuffixes = (".html", ".htm")
htmlFormat = "html"
textFormat = "text"


def format_for_path(path: Path) -> str:
    return htmlFormat if path.suffix.lower() in htmlSuffixes else textFormat


@dataclass(slots=True)
class Document:
    path: Path | None = None
    # Para documentos de texto simples (content_format "text"), guarda o texto puro.
    html_content: str = ""
    is_modified: bool = False
    encoding: str = "utf-8"
    document_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content_format: str = htmlFormat

    @property
    def is_plain_text(self) -> bool:
        return self.content_format == textFormat

    @property
    def title(self) -> str:
        return self.path.name if self.path else untitledTitle
