"""Sublinha em vermelho as palavras que o corretor não reconhece."""
from __future__ import annotations

from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from domain.interfaces.spell_checker import SpellChecker
from domain.word_tokenizer import find_words, should_check


class SpellHighlighter(QSyntaxHighlighter):
    """O Qt chama highlightBlock só para os blocos alterados, sem reprocessar o texto todo."""

    def __init__(self, document: QTextDocument, spellChecker: SpellChecker) -> None:
        super().__init__(document)
        self.spellChecker = spellChecker
        self.ignoredWords: set[str] = set()
        self.enabled = spellChecker.is_available()

        self.errorFormat = QTextCharFormat()
        self.errorFormat.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)
        self.errorFormat.setUnderlineColor(QColor("red"))

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled and self.spellChecker.is_available()
        self.rehighlight()

    def set_spell_checker(self, spellChecker: SpellChecker) -> None:
        self.spellChecker = spellChecker
        self.ignoredWords.clear()
        self.enabled = spellChecker.is_available()
        self.rehighlight()

    def ignore_word(self, word: str) -> None:
        self.ignoredWords.add(word)
        self.rehighlight()

    def is_misspelled(self, word: str) -> bool:
        if not self.enabled or word in self.ignoredWords or not should_check(word):
            return False
        return not self.spellChecker.is_correct(word)

    def highlightBlock(self, text: str) -> None:
        if not self.enabled or not text:
            return
        for start, length, word in find_words(text):
            if self.is_misspelled(word):
                self.setFormat(start, length, self.errorFormat)
