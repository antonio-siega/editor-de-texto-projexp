"""Verificação ortográfica com Spylls (Hunspell em Python puro, instala em qualquer sistema)."""
from __future__ import annotations

import logging
import sys
import threading

from infrastructure.spellcheck.dictionary_manager import DictionaryManager

logger = logging.getLogger(__name__)

defaultLanguage = "pt_BR"
maxSuggestions = 6
# As melhores sugestões saem em milissegundos; as etapas finais do Spylls podem levar
# vários segundos. O menu mostra o que foi encontrado dentro deste prazo.
suggestionTimeLimit = 0.8


class SpellCheckerUnavailableError(Exception):
    """Spylls não está instalado ou o dicionário não foi encontrado."""


class SuggestionsCancelled(Exception):
    """Interrompe a busca de sugestões quando o prazo termina."""


def ignore_cancelled_suggestions(unraisable, previousHook=sys.unraisablehook) -> None:
    """A interrupção também atinge geradores internos do Spylls ao serem fechados;
    o Python avisaria "Exception ignored" no console, o que aqui é esperado."""
    if not isinstance(unraisable.exc_value, SuggestionsCancelled):
        previousHook(unraisable)


sys.unraisablehook = ignore_cancelled_suggestions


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
        suggestions: list[str] = []
        stopEvent = threading.Event()

        def stop_when_requested(_frame, _event, _arg):
            # Chamado a cada função Python executada nesta thread: encerra a busca
            # assim que o prazo termina, sem deixar a thread ocupando o processador.
            if stopEvent.is_set():
                raise SuggestionsCancelled
            return None

        def collect_suggestions() -> None:
            sys.settrace(stop_when_requested)
            try:
                for suggestion in self.dictionary.suggest(word):
                    suggestions.append(suggestion)
                    if len(suggestions) >= maxSuggestions:
                        return
            except SuggestionsCancelled:
                pass
            except Exception:  # noqa: BLE001 - falha nas sugestões não pode derrubar o menu
                logger.exception("Erro ao gerar sugestões para %r", word)
            finally:
                sys.settrace(None)

        worker = threading.Thread(target=collect_suggestions, daemon=True)
        worker.start()
        worker.join(suggestionTimeLimit)
        stopEvent.set()
        worker.join(suggestionTimeLimit)
        return list(suggestions)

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
