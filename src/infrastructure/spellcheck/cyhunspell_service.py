"""Verificação ortográfica com CyHunspell."""
from __future__ import annotations

import logging

from infrastructure.spellcheck.dictionary_manager import DictionaryManager

logger = logging.getLogger(__name__)

defaultLanguage = "pt_BR"
maxSuggestions = 6


class SpellCheckerUnavailableError(Exception):
    """CyHunspell não está instalado ou o dicionário não foi encontrado."""


class CyHunspellService:
    """Carrega o Hunspell uma única vez e reaproveita a instância."""

    def __init__(self, language: str = defaultLanguage, dictionaryManager: DictionaryManager | None = None) -> None:
        try:
            from hunspell import Hunspell
        except ImportError as error:
            raise SpellCheckerUnavailableError(
                "CyHunspell não está instalado (pip install cyhunspell)."
            ) from error

        manager = dictionaryManager or DictionaryManager()
        dictionaryDir = manager.find_dictionary_dir(language)
        if dictionaryDir is None:
            raise SpellCheckerUnavailableError(
                f"Dicionário {language}.dic/{language}.aff não encontrado em src/resources/dictionaries."
            )

        self.language = language
        self.hunspell = Hunspell(language, hunspell_data_dir=str(dictionaryDir))
        self.resultCache: dict[str, bool] = {}

    def is_available(self) -> bool:
        return self.hunspell is not None

    def is_correct(self, word: str) -> bool:
        cachedResult = self.resultCache.get(word)
        if cachedResult is not None:
            return cachedResult
        isCorrect = self.hunspell.spell(word)
        if not isCorrect and "-" in word:
            # Palavras compostas ("guarda-chuva", "fazê-lo"): aceita se todas as partes forem válidas.
            wordParts = [part for part in word.split("-") if part]
            isCorrect = bool(wordParts) and all(self.hunspell.spell(part) for part in wordParts)
        self.resultCache[word] = isCorrect
        return isCorrect

    def suggest(self, word: str) -> list[str]:
        return list(self.hunspell.suggest(word))[:maxSuggestions]

    def add_word(self, word: str) -> None:
        self.hunspell.add(word)
        self.resultCache[word] = True

    def close(self) -> None:
        self.resultCache.clear()
        self.hunspell = None


class NullSpellChecker:
    """Usado quando o CyHunspell não está disponível: o editor funciona sem verificação."""

    def __init__(self, reason: str = "") -> None:
        self.reason = reason

    def is_available(self) -> bool:
        return False

    def is_correct(self, word: str) -> bool:
        return True

    def suggest(self, word: str) -> list[str]:
        return []

    def add_word(self, word: str) -> None:
        pass

    def close(self) -> None:
        pass


def create_spell_checker(language: str = defaultLanguage, dictionaryManager: DictionaryManager | None = None):
    """Devolve o CyHunspellService ou, se não for possível, um NullSpellChecker."""
    try:
        return CyHunspellService(language, dictionaryManager)
    except SpellCheckerUnavailableError as error:
        logger.warning("Verificação ortográfica desativada: %s", error)
        return NullSpellChecker(str(error))
