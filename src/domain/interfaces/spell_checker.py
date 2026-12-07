"""Contrato do serviço de verificação ortográfica."""
from __future__ import annotations

from typing import Protocol


class SpellChecker(Protocol):
    def is_available(self) -> bool:
        """False quando não há dicionário carregado; a verificação fica desligada."""
        ...

    def is_correct(self, word: str) -> bool:
        ...

    def suggest(self, word: str) -> list[str]:
        ...

    def add_word(self, word: str) -> None:
        """Aceita a palavra apenas durante a sessão atual."""
        ...

    def close(self) -> None:
        ...
