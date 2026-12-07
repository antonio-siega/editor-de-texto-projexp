from pathlib import Path

import pytest

from infrastructure.spellcheck.cyhunspell_service import NullSpellChecker, create_spell_checker
from infrastructure.spellcheck.dictionary_manager import DictionaryManager


def test_dictionary_manager_finds_dic_and_aff(tmp_path: Path):
    (tmp_path / "pt_BR.dic").write_text("1\ncasa\n", encoding="utf-8")
    (tmp_path / "pt_BR.aff").write_text("SET UTF-8\n", encoding="utf-8")
    manager = DictionaryManager(extraDirs=[tmp_path])
    assert manager.find_dictionary_dir("pt_BR") == tmp_path
    assert "pt_BR" in manager.available_languages()


def test_missing_dictionary_falls_back_to_null_checker(tmp_path: Path):
    checker = create_spell_checker("xx_INEXISTENTE", DictionaryManager(extraDirs=[tmp_path]))
    assert isinstance(checker, NullSpellChecker)
    assert not checker.is_available()
    assert checker.is_correct("qualquercoisa")
    assert checker.suggest("qualquercoisa") == []


def test_cyhunspell_with_portuguese_dictionary():
    pytest.importorskip("hunspell")
    if DictionaryManager().find_dictionary_dir("pt_BR") is None:
        pytest.skip("pt_BR.dic/pt_BR.aff não estão em src/resources/dictionaries")
    checker = create_spell_checker("pt_BR")
    assert checker.is_available()
    assert checker.is_correct("coração")
    assert checker.is_correct("guarda-chuva")
    assert not checker.is_correct("coraçao")
    assert "coração" in checker.suggest("coraçao")
    checker.add_word("sendHUB")
    assert checker.is_correct("sendHUB")
    checker.close()
