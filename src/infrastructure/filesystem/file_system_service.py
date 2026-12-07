"""Validações de pasta e listagem de PDFs da pasta de trabalho."""
from __future__ import annotations

from pathlib import Path


class FileSystemService:
    def is_valid_folder(self, folder: Path | str | None) -> bool:
        return bool(folder) and Path(folder).is_dir()

    def list_pdfs(self, folder: Path | str) -> list[Path]:
        """PDFs da pasta (sem subpastas), em ordem alfabética."""
        folderPath = Path(folder)
        return sorted(
            (item for item in folderPath.iterdir() if item.is_file() and item.suffix.lower() == ".pdf"),
            key=lambda item: item.name.lower(),
        )
