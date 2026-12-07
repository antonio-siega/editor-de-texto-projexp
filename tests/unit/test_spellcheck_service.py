import time
from pathlib import Path

import pytest

from infrastructure.spellcheck.dictionary_manager import DictionaryManager
from infrastructure.spellcheck.spylls_service import NullSpellChecker, SpyllsService, create_spell_checker


def write_dictionary(folder: Path, language: str, words: list[str]) -> None:
    (folder / f"{language}.aff").write_text("SET UTF-8\nTRY aeiouçãõáéíóú\n", encoding="utf-8")
    (folder / f"{language}.dic").write_text(f"{len(words)}\n" + "\n".join(words) + "\n", encoding="utf-8")


def test_dictionary_manager_finds_dic_and_aff(tmp_path: Path):
    write_dictionary(tmp_path, "pt_BR", ["casa"])
    manager = DictionaryManager(extraDirs=[tmp_path])
    assert manager.find_dictionary_dir("pt_BR") == tmp_path
    assert "pt_BR" in manager.available_languages()


def test_missing_dictionary_falls_back_to_null_checker(tmp_path: Path):
    checker = create_spell_checker("xx_INEXISTENTE", DictionaryManager(extraDirs=[tmp_path]))
    assert isinstance(checker, NullSpellChecker)
    assert not checker.is_available()
    assert checker.is_correct("qualquercoisa")
    assert checker.suggest("qualquercoisa") == []


def test_spylls_checks_and_suggests_words(tmp_path: Path):
    pytest.importorskip("spylls")
    write_dictionary(tmp_path, "xx_TESTE", ["coração", "guarda", "chuva", "casa"])
    checker = create_spell_checker("xx_TESTE", DictionaryManager(extraDirs=[tmp_path]))
    assert isinstance(checker, SpyllsService)
    assert checker.is_available()
    assert checker.is_correct("coração")
    assert checker.is_correct("guarda-chuva")
    assert not checker.is_correct("coraçao")
    assert "coração" in checker.suggest("coraçao")

    checker.add_word("sendHUB")
    assert checker.is_correct("sendHUB")
    checker.close()
    assert not checker.is_available()


def test_portuguese_dictionary_when_installed():
    pytest.importorskip("spylls")
    if DictionaryManager().find_dictionary_dir("pt_BR") is None:
        pytest.skip("pt_BR.dic/pt_BR.aff não estão em src/resources/dictionaries")
    checker = create_spell_checker("pt_BR")
    assert checker.is_available()
    assert checker.is_correct("coração")
    assert not checker.is_correct("coraçao")


class SlowDictionary:
    """Gera uma sugestão rápida e depois fica "pensando", como o Spylls em palavras difíceis."""

    def lookup(self, word: str) -> bool:
        return False

    def suggest(self, word: str):
        yield "rapida"
        while True:
            self.keep_working()

    def keep_working(self) -> None:
        pass


def test_suggestions_respect_time_limit(monkeypatch):
    from infrastructure.spellcheck import spylls_service

    monkeypatch.setattr(spylls_service, "suggestionTimeLimit", 0.2)
    checker = SpyllsService.__new__(SpyllsService)
    checker.dictionary = SlowDictionary()
    startTime = time.perf_counter()
    assert checker.suggest("palavra") == ["rapida"]
    assert time.perf_counter() - startTime < 1.0


def test_loader_delivers_spell_checker_on_ui_thread(tmp_path: Path):
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    from PySide6.QtCore import QCoreApplication

    from presentation.spellcheck.spell_checker_loader import SpellCheckerLoader

    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    received = []
    loader = SpellCheckerLoader(lambda language: NullSpellChecker(language))
    loader.loaded.connect(lambda language, checker: received.append((language, checker)))
    loader.load("pt_BR")
    for _attempt in range(200):
        QCoreApplication.processEvents()
        if received:
            break
        time.sleep(0.01)
    assert received and received[0][0] == "pt_BR"
    assert isinstance(received[0][1], NullSpellChecker)
