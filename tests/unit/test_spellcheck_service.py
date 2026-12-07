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
