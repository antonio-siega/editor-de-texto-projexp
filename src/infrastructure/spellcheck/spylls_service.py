"""Verificação ortográfica com Spylls (Hunspell em Python puro, instala em qualquer sistema)."""
from __future__ import annotations

import logging
from itertools import islice

from infrastructure.spellcheck.dictionary_manager import DictionaryManager

logger = logging.getLogger(__name__)

defaultLanguage = "pt_BR"
maxSuggestions = 6


class SpellCheckerUnavailableError(Exception):
    """Spylls não está instalado ou o dicionário não foi encontrado."""


class SpyllsService:
    """Carrega o dicionário uma única vez e guarda em cache as palavras já verificadas."""

    def __init__(self, language: str = defaultLanguage, dictionaryManager: DictionaryManager | None = None) -> None:
        try:
            from spylls.hunspell import Dictionary
        except ImportError as error:
            raise SpellCheckerUnavailableError("Spylls não está instalado (pip install spylls).") from error

        manager = dictionaryManager or DictionaryManager()
        dictionaryDir = manager.find_dictionary_dir(language)
        if dictionaryDir is None:
            raise SpellCheckerUnavailableError(
                f"Dicionário {language}.dic/{language}.aff não encontrado em src/resources/dictionaries."
            )

        try:
            # from_files recebe o caminho sem extensão e lê o .dic e o .aff.
            self.dictionary = Dictionary.from_files(str(dictionaryDir / language))
        except Exception as error:  # noqa: BLE001 - dicionário corrompido não pode derrubar o editor
            raise SpellCheckerUnavailableError(f"Não foi possível carregar o dicionário {language}: {error}") from error

        self.language = language
        self.addedWords: set[str] = set()
        self.resultCache: dict[str, bool] = {}

    def is_available(self) -> bool:
        return self.dictionary is not None

    def is_correct(self, word: str) -> bool:
        cachedResult = self.resultCache.get(word)
        if cachedResult is not None:
            return cachedResult
        isCorrect = word in self.addedWords or self.dictionary.lookup(word)
        if not isCorrect and "-" in word:
            # Palavras compostas ("guarda-chuva", "fazê-lo"): aceita se todas as partes forem válidas.
            wordParts = [part for part in word.split("-") if part]
            isCorrect = bool(wordParts) and all(self.dictionary.lookup(part) for part in wordParts)
        self.resultCache[word] = isCorrect
        return isCorrect

    def suggest(self, word: str) -> list[str]:
        # suggest() é um gerador; islice evita calcular sugestões que não serão exibidas.
        return list(islice(self.dictionary.suggest(word), maxSuggestions))

    def add_word(self, word: str) -> None:
        """Aceita a palavra durante a sessão atual."""
        self.addedWords.add(word)
        self.resultCache[word] = True

    def close(self) -> None:
        self.resultCache.clear()
        self.addedWords.clear()
        self.dictionary = None


class NullSpellChecker:
    """Usado quando o Spylls ou o dicionário não estão disponíveis: o editor funciona sem verificação."""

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
    """Devolve o SpyllsService ou, se não for possível, um NullSpellChecker."""
    try:
        return SpyllsService(language, dictionaryManager)
    except SpellCheckerUnavailableError as error:
        logger.warning("Verificação ortográfica desativada: %s", error)
        return NullSpellChecker(str(error))
