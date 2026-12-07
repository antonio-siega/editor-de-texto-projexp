"""Localiza os arquivos de dicionário Hunspell (.dic e .aff)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

dictionaryEnvironmentVariable = "EDITOR_DICTIONARY_DIR"


def bundled_dictionaries_dir() -> Path:
    """Pasta src/resources/dictionaries, inclusive dentro do executável do PyInstaller."""
    bundleRoot = getattr(sys, "_MEIPASS", None)
    if bundleRoot:
        return Path(bundleRoot) / "resources" / "dictionaries"
    return Path(__file__).resolve().parents[2] / "resources" / "dictionaries"


class DictionaryManager:
    def __init__(self, extraDirs: list[Path] | None = None) -> None:
        self.extraDirs = [Path(directory) for directory in (extraDirs or [])]

    def search_dirs(self) -> list[Path]:
        searchDirs = list(self.extraDirs)
        environmentDir = os.environ.get(dictionaryEnvironmentVariable)
        if environmentDir:
            searchDirs.append(Path(environmentDir))
        searchDirs.append(bundled_dictionaries_dir())
        # Pastas padrão do sistema (Linux e macOS).
        searchDirs += [
            Path("/usr/share/hunspell"),
            Path("/usr/share/myspell/dicts"),
            Path("/Library/Spelling"),
            Path.home() / "Library" / "Spelling",
        ]
        return searchDirs

    def find_dictionary_dir(self, language: str) -> Path | None:
        for directory in self.search_dirs():
            if (directory / f"{language}.dic").is_file() and (directory / f"{language}.aff").is_file():
                return directory
        return None

    def available_languages(self) -> list[str]:
        languages = set()
        for directory in self.search_dirs():
            if directory.is_dir():
                for dictionaryFile in directory.glob("*.dic"):
                    if dictionaryFile.with_suffix(".aff").is_file():
                        languages.add(dictionaryFile.stem)
        return sorted(languages)
