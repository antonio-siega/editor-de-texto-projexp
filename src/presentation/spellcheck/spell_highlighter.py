"""Destaque do editor: cores de sintaxe em arquivos de código e palavras erradas sublinhadas."""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from domain.code_syntax import Language, proseKinds, tokenize_line
from domain.interfaces.spell_checker import SpellChecker
from domain.word_tokenizer import find_words, should_check
from presentation.themes.theme_manager import syntaxColors

italicKinds = frozenset({"comment"})
boldKinds = frozenset({"heading", "emphasis"})


def is_dark_palette() -> bool:
    return QGuiApplication.palette().color(QPalette.ColorRole.Base).lightness() < 128


def create_syntax_formats() -> dict[str, QTextCharFormat]:
    colors = syntaxColors["dark" if is_dark_palette() else "light"]
    formats = {}
    for kind, color in colors.items():
        textFormat = QTextCharFormat()
        textFormat.setForeground(QColor(color))
        if kind in italicKinds:
            textFormat.setFontItalic(True)
        if kind in boldKinds:
            textFormat.setFontWeight(QFont.Weight.Bold)
        formats[kind] = textFormat
    return formats


class SpellHighlighter(QSyntaxHighlighter):
    """O Qt chama highlightBlock só para os blocos alterados, sem reprocessar o texto todo.

    Um documento aceita um único QSyntaxHighlighter, por isso a sintaxe e a
    ortografia ficam na mesma classe. Em código, só comentários e strings passam
    pelo corretor; nomes de variáveis e funções ficariam todos sublinhados.
    """

    def __init__(self, document: QTextDocument, spellChecker: SpellChecker) -> None:
        super().__init__(document)
        self.spellChecker = spellChecker
        self.ignoredWords: set[str] = set()
        self.enabled = spellChecker.is_available()
        self.language: Language | None = None
        self.syntaxFormats = create_syntax_formats()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled and self.spellChecker.is_available()
        self.rehighlight()

    def set_spell_checker(self, spellChecker: SpellChecker) -> None:
        self.spellChecker = spellChecker
        self.ignoredWords.clear()
        self.enabled = spellChecker.is_available()
        self.rehighlight()

    def set_language(self, language: Language | None) -> None:
        if language is not self.language:
            self.language = language
            self.rehighlight()

    def refresh_colors(self) -> None:
        """Refaz as cores depois de trocar o tema claro/escuro."""
        self.syntaxFormats = create_syntax_formats()
        if self.language is not None:
            self.rehighlight()

    def ignore_word(self, word: str) -> None:
        self.ignoredWords.add(word)
        self.rehighlight()

    def is_misspelled(self, word: str) -> bool:
        if not self.enabled or word in self.ignoredWords or not should_check(word):
            return False
        return not self.spellChecker.is_correct(word)

    def highlightBlock(self, text: str) -> None:
        proseRanges = self.highlight_syntax(text)
        if not self.enabled or not text:
            return
        for start, length, word in find_words(text):
            if proseRanges is not None and not any(
                rangeStart <= start and start + length <= rangeEnd for rangeStart, rangeEnd in proseRanges
            ):
                continue
            if self.is_misspelled(word):
                self.underline(start, length)

    def highlight_syntax(self, text: str) -> list[tuple[int, int]] | None:
        """Pinta o bloco e devolve os trechos que o corretor deve verificar (None = todos)."""
        if self.language is None:
            return None
        tokens, nextState = tokenize_line(self.language, text, max(self.previousBlockState(), 0))
        self.setCurrentBlockState(nextState)
        for token in tokens:
            tokenFormat = self.syntaxFormats.get(token.kind)
            if tokenFormat is not None:
                self.setFormat(token.start, token.length, tokenFormat)
        if self.language.isProse:
            return None
        return [(token.start, token.start + token.length) for token in tokens if token.kind in proseKinds]

    def underline(self, start: int, length: int) -> None:
        # Mantém a cor da sintaxe e só acrescenta o sublinhado ondulado.
        for position in range(start, start + length):
            charFormat = self.format(position)
            charFormat.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)
            charFormat.setUnderlineColor(QColor("red"))
            self.setFormat(position, 1, charFormat)
