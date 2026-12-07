"""Modelo do documento de texto editado no aplicativo."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path

untitledTitle = "Sem título"


@dataclass(slots=True)
class Document:
    path: Path | None = None
    html_content: str = ""
    is_modified: bool = False
    encoding: str = "utf-8"
    document_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def title(self) -> str:
        return self.path.name if self.path else untitledTitle
