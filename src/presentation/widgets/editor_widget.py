"""Editor de texto com barra de formatação e verificação ortográfica.

O widget não grava arquivos: expõe get_html()/set_html() e emite
save_requested; a gravação é feita pelo DocumentController.
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QFont,
    QKeySequence,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFontComboBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from domain.code_syntax import Language
from domain.interfaces.spell_checker import SpellChecker
from domain.word_tokenizer import find_words
from presentation.spellcheck.spell_highlighter import SpellHighlighter
from presentation.widgets.line_number_area import LineNumberArea
from presentation.themes.icons import themed_icon

fontSizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 48, 72]
defaultFontFamily = "Arial"
defaultFontSize = 12
# Texto simples (.txt, .md, código) usa fonte monoespaçada, como nos editores de código.
plainTextFontFamilies = ["Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "monospace"]
plainTextFontSize = 11
# Respiro em volta do texto. Margens da viewport, e não do documento: alterar a margem
# do QTextDocument conta como edição e marcaria um documento novo como modificado.
editorMargin = 24
modifiedMark = "●"


class SpellCheckTextEdit(QTextEdit):
    """QTextEdit com sugestões de correção no menu de contexto."""

    def __init__(self, spellChecker: SpellChecker, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spellChecker = spellChecker
        self.highlighter = SpellHighlighter(self.document(), spellChecker)
        self.lineNumberArea = LineNumberArea(self)
        self.lineNumberArea.hide()
        self.update_viewport_margins()

    def set_line_numbers_visible(self, visible: bool) -> None:
        self.lineNumberArea.setVisible(visible)
        self.update_viewport_margins()

    def update_viewport_margins(self) -> None:
        """Margem esquerda reservada para os números de linha, quando visíveis."""
        # isHidden e não isVisible: com a janela ainda fechada, isVisible é sempre False
        # e a margem ficava estreita, com os números cobrindo o começo das linhas.
        leftMargin = self.lineNumberArea.area_width() if not self.lineNumberArea.isHidden() else editorMargin
        self.setViewportMargins(leftMargin, editorMargin // 2, editorMargin, editorMargin // 2)
        self.place_line_number_area()

    def place_line_number_area(self) -> None:
        contents = self.contentsRect()
        self.lineNumberArea.setGeometry(
            contents.left(), contents.top(), self.lineNumberArea.area_width(), contents.height()
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.place_line_number_area()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.highlighter.refresh_colors()

    def set_spell_checker(self, spellChecker: SpellChecker) -> None:
        self.spellChecker = spellChecker
        self.highlighter.set_spell_checker(spellChecker)

    def contextMenuEvent(self, event) -> None:
        menu = self.createStandardContextMenu(event.globalPos())
        wordCursor = self.word_cursor_at(event.pos())
        if wordCursor is not None:
            word = wordCursor.selectedText()
            if self.highlighter.is_misspelled(word):
                self.add_spelling_actions(menu, wordCursor, word)
        menu.exec(event.globalPos())

    def word_cursor_at(self, position) -> QTextCursor | None:
        """Cursor com a palavra sob o mouse selecionada, usando a mesma regra do destaque."""
        cursor = self.cursorForPosition(position)
        block = cursor.block()
        offsetInBlock = cursor.positionInBlock()
        for start, length, _word in find_words(block.text()):
            if start <= offsetInBlock <= start + length:
                wordCursor = QTextCursor(block)
                wordCursor.setPosition(block.position() + start)
                wordCursor.setPosition(block.position() + start + length, QTextCursor.MoveMode.KeepAnchor)
                return wordCursor
        return None

    def add_spelling_actions(self, menu: QMenu, wordCursor: QTextCursor, word: str) -> None:
        firstAction = menu.actions()[0] if menu.actions() else None
        newActions = []

        suggestions = self.spellChecker.suggest(word)
        for suggestion in suggestions:
            suggestionAction = QAction(suggestion, menu)
            boldFont = suggestionAction.font()
            boldFont.setBold(True)
            suggestionAction.setFont(boldFont)
            suggestionAction.triggered.connect(
                lambda _checked=False, text=suggestion: self.replace_word(wordCursor, text)
            )
            newActions.append(suggestionAction)
        if not suggestions:
            emptyAction = QAction("(sem sugestões)", menu)
            emptyAction.setEnabled(False)
            newActions.append(emptyAction)

        addAction = QAction(f"Adicionar \u201c{word}\u201d ao dicionário", menu)
        addAction.triggered.connect(lambda _checked=False: self.add_to_dictionary(word))
        ignoreAction = QAction("Ignorar", menu)
        ignoreAction.triggered.connect(lambda _checked=False: self.highlighter.ignore_word(word))
        newActions += [self.separator(menu), addAction, ignoreAction, self.separator(menu)]

        menu.insertActions(firstAction, newActions)

    @staticmethod
    def separator(menu: QMenu) -> QAction:
        separatorAction = QAction(menu)
        separatorAction.setSeparator(True)
        return separatorAction

    def replace_word(self, wordCursor: QTextCursor, replacement: str) -> None:
        # insertText mantém a formatação da palavra original.
        wordCursor.beginEditBlock()
        wordCursor.insertText(replacement)
        wordCursor.endEditBlock()

    def add_to_dictionary(self, word: str) -> None:
        self.spellChecker.add_word(word)
        self.highlighter.rehighlight()


class EditorWidget(QWidget):
    document_modified = Signal(bool)
    save_requested = Signal()
    text_changed = Signal()

    def __init__(self, spellChecker: SpellChecker, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.spellChecker = spellChecker

        self.isPlainText = False
        self.lineNumbersEnabled = True
        self.richTextFont = QFont(defaultFontFamily, defaultFontSize)
        self.plainTextFont = QFont()
        self.plainTextFont.setFamilies(plainTextFontFamilies)
        self.plainTextFont.setPointSize(plainTextFontSize)

        self.textEdit = SpellCheckTextEdit(spellChecker, self)
        self.textEdit.setObjectName("documentEditor")
        self.textEdit.setAcceptRichText(True)
        self.textEdit.document().setDefaultFont(self.richTextFont)

        # Aba com o nome do documento, como nos editores de código.
        self.tabLabel = QLabel()
        self.tabLabel.setObjectName("editorTab")
        tabBar = QWidget(self)
        tabBar.setObjectName("editorTabBar")
        tabBar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        tabLayout = QHBoxLayout(tabBar)
        tabLayout.setContentsMargins(0, 0, 0, 0)
        tabLayout.addWidget(self.tabLabel)
        tabLayout.addStretch(1)
        self.set_document_title("Sem título", False)

        self.toolBar = QToolBar("Formatação", self)
        self.toolBar.setObjectName("formatBar")
        self.toolBar.setIconSize(QSize(16, 16))
        self.build_toolbar()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(tabBar)
        layout.addWidget(self.toolBar)
        layout.addWidget(self.textEdit)

        self.textEdit.currentCharFormatChanged.connect(self.sync_format_controls)
        self.textEdit.cursorPositionChanged.connect(self.sync_alignment_controls)
        self.textEdit.document().modificationChanged.connect(self.document_modified.emit)
        self.textEdit.textChanged.connect(self.text_changed.emit)
        self.sync_format_controls(self.textEdit.currentCharFormat())
        self.sync_alignment_controls()

    # ---------- contrato ----------

    def get_html(self) -> str:
        return self.textEdit.toHtml()

    def set_html(self, html: str) -> None:
        """Substitui o conteúdo e marca o documento como não modificado."""
        self.set_plain_text_mode(False)
        self.textEdit.highlighter.set_language(None)
        self.textEdit.setHtml(html)
        self.finish_loading()

    def get_plain_text(self) -> str:
        return self.textEdit.toPlainText()

    def set_plain_text(self, text: str, language: Language | None = None) -> None:
        """Abre texto simples: sem formatação, com fonte monoespaçada e cores de sintaxe se for código."""
        self.set_plain_text_mode(True)
        self.set_language(language)
        # Sem isso, o texto herdaria a formatação do último documento (ex.: um título em negrito).
        self.textEdit.clear()
        self.textEdit.setCurrentCharFormat(QTextCharFormat())
        self.textEdit.setPlainText(text)
        self.finish_loading()

    def finish_loading(self) -> None:
        self.textEdit.document().setModified(False)
        self.textEdit.moveCursor(QTextCursor.MoveOperation.Start)

    def set_plain_text_mode(self, enabled: bool) -> None:
        self.isPlainText = enabled
        self.textEdit.setAcceptRichText(not enabled)
        self.textEdit.document().setDefaultFont(self.plainTextFont if enabled else self.richTextFont)
        for control in self.formattingControls:
            control.setEnabled(not enabled)
        # A fonte muda entre os modos, então a largura da coluna de números também.
        self.textEdit.set_line_numbers_visible(self.lineNumbersEnabled)

    def set_language(self, language: Language | None) -> None:
        self.textEdit.highlighter.set_language(language)

    def set_line_numbers_enabled(self, enabled: bool) -> None:
        self.lineNumbersEnabled = enabled
        self.textEdit.set_line_numbers_visible(enabled)

    def set_document_title(self, title: str, isModified: bool) -> None:
        self.tabLabel.setText(f"{title}  {modifiedMark}" if isModified else title)

    def is_modified(self) -> bool:
        return self.textEdit.document().isModified()

    def set_modified(self, modified: bool) -> None:
        self.textEdit.document().setModified(modified)

    def word_count(self) -> int:
        return len(self.textEdit.toPlainText().split())

    def set_default_font(self, family: str, size: int) -> None:
        self.richTextFont = QFont(family, size)
        if not self.isPlainText:
            self.textEdit.document().setDefaultFont(self.richTextFont)

    def set_spell_checker(self, spellChecker: SpellChecker) -> None:
        self.spellChecker = spellChecker
        self.textEdit.set_spell_checker(spellChecker)
        self.update_spellcheck_action()

    def set_spellcheck_enabled(self, enabled: bool) -> None:
        self.spellcheckAction.setChecked(enabled and self.spellChecker.is_available())

    # ---------- formatação ----------

    def merge_format(self, charFormat: QTextCharFormat) -> None:
        # Aplica à seleção ou, sem seleção, ao que for digitado em seguida.
        self.textEdit.mergeCurrentCharFormat(charFormat)
        self.textEdit.setFocus()

    def set_bold(self, enabled: bool) -> None:
        charFormat = QTextCharFormat()
        fontWeight = QFont.Weight.Bold if enabled else QFont.Weight.Normal
        charFormat.setFontWeight(fontWeight.value)
        self.merge_format(charFormat)

    def set_italic(self, enabled: bool) -> None:
        charFormat = QTextCharFormat()
        charFormat.setFontItalic(enabled)
        self.merge_format(charFormat)

    def set_underline(self, enabled: bool) -> None:
        charFormat = QTextCharFormat()
        charFormat.setFontUnderline(enabled)
        self.merge_format(charFormat)

    def set_strikeout(self, enabled: bool) -> None:
        charFormat = QTextCharFormat()
        charFormat.setFontStrikeOut(enabled)
        self.merge_format(charFormat)

    def set_font_family(self, family: str) -> None:
        charFormat = QTextCharFormat()
        charFormat.setFontFamilies([family])
        self.merge_format(charFormat)

    def set_font_size(self, size: float) -> None:
        if size <= 0:
            return
        charFormat = QTextCharFormat()
        charFormat.setFontPointSize(size)
        self.merge_format(charFormat)

    def set_alignment(self, alignment: Qt.AlignmentFlag) -> None:
        self.textEdit.setAlignment(alignment | Qt.AlignmentFlag.AlignAbsolute)
        self.textEdit.setFocus()

    # ---------- barra de formatação ----------

    def build_toolbar(self) -> None:
        self.fontCombo = QFontComboBox(self.toolBar)
        self.fontCombo.setToolTip("Fonte")
        self.fontCombo.setMaximumWidth(170)  # deixa espaço para os botões de formatação
        self.fontCombo.currentFontChanged.connect(lambda font: self.set_font_family(font.family()))
        self.toolBar.addWidget(self.fontCombo)

        self.sizeCombo = QComboBox(self.toolBar)
        self.sizeCombo.setEditable(True)
        self.sizeCombo.setToolTip("Tamanho da fonte")
        self.sizeCombo.addItems([str(size) for size in fontSizes])
        self.sizeCombo.setMinimumContentsLength(3)
        self.sizeCombo.textActivated.connect(self.on_size_text)
        self.toolBar.addWidget(self.sizeCombo)
        self.toolBar.addSeparator()

        self.boldAction = self.create_format_action("N", "Negrito", QKeySequence.StandardKey.Bold, self.set_bold)
        self.italicAction = self.create_format_action("I", "Itálico", QKeySequence.StandardKey.Italic, self.set_italic)
        self.underlineAction = self.create_format_action(
            "S", "Sublinhado", QKeySequence.StandardKey.Underline, self.set_underline
        )
        self.strikeoutAction = self.create_format_action(
            "T", "Tachado", QKeySequence("Ctrl+Shift+X"), self.set_strikeout
        )
        self.style_action_font(self.boldAction, bold=True)
        self.style_action_font(self.italicAction, italic=True)
        self.style_action_font(self.underlineAction, underline=True)
        self.style_action_font(self.strikeoutAction, strikeout=True)
        self.toolBar.addSeparator()

        self.alignmentGroup = QActionGroup(self)
        self.alignmentGroup.setExclusive(True)
        self.alignLeftAction = self.create_alignment_action(
            "align-left", "Alinhar à esquerda", "Ctrl+L", Qt.AlignmentFlag.AlignLeft
        )
        self.alignCenterAction = self.create_alignment_action(
            "align-center", "Centralizar", "Ctrl+E", Qt.AlignmentFlag.AlignHCenter
        )
        self.alignRightAction = self.create_alignment_action(
            "align-right", "Alinhar à direita", "Ctrl+R", Qt.AlignmentFlag.AlignRight
        )
        self.alignJustifyAction = self.create_alignment_action(
            "align-justify", "Justificar", "Ctrl+J", Qt.AlignmentFlag.AlignJustify
        )
        self.toolBar.addSeparator()

        self.spellcheckAction = QAction(themed_icon("spellcheck"), "Verificação ortográfica", self)
        self.spellcheckAction.setCheckable(True)
        self.spellcheckAction.toggled.connect(self.textEdit.highlighter.set_enabled)
        self.toolBar.addAction(self.spellcheckAction)
        self.update_spellcheck_action()

        # Controles desativados em texto simples, que não guarda formatação.
        self.formattingControls = [
            self.fontCombo, self.sizeCombo, self.boldAction, self.italicAction, self.underlineAction,
            self.strikeoutAction, *self.alignmentGroup.actions(),
        ]
        # Botão de "mais ações" quando a barra não cabe na largura do painel.
        extensionButton = self.toolBar.findChild(QToolButton, "qt_toolbar_ext_button")
        if extensionButton is not None:
            extensionButton.setIcon(themed_icon("more"))

    def create_format_action(self, text, toolTip, shortcut, slot) -> QAction:
        action = QAction(text, self)
        action.setCheckable(True)
        action.setShortcut(shortcut)
        action.setToolTip(f"{toolTip} ({QKeySequence(shortcut).toString(QKeySequence.SequenceFormat.NativeText)})")
        # Atalhos valem só com o foco no editor, sem conflitar com o painel de PDF.
        action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        action.triggered.connect(slot)
        self.addAction(action)
        self.toolBar.addAction(action)
        return action

    def create_alignment_action(self, iconName, toolTip, shortcut, alignment) -> QAction:
        action = QAction(themed_icon(iconName), toolTip, self)
        action.setCheckable(True)
        action.setShortcut(QKeySequence(shortcut))
        action.setToolTip(f"{toolTip} ({shortcut})")
        action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        action.triggered.connect(lambda _checked=False: self.set_alignment(alignment))
        self.alignmentGroup.addAction(action)
        self.addAction(action)
        self.toolBar.addAction(action)
        return action

    @staticmethod
    def style_action_font(action: QAction, bold=False, italic=False, underline=False, strikeout=False) -> None:
        actionFont = action.font()
        actionFont.setBold(bold)
        actionFont.setItalic(italic)
        actionFont.setUnderline(underline)
        actionFont.setStrikeOut(strikeout)
        action.setFont(actionFont)

    def update_spellcheck_action(self) -> None:
        isAvailable = self.spellChecker.is_available()
        self.spellcheckAction.setEnabled(isAvailable)
        self.spellcheckAction.setChecked(isAvailable and self.textEdit.highlighter.enabled)
        if isAvailable:
            self.spellcheckAction.setToolTip("Verificação ortográfica")
        else:
            reason = getattr(self.spellChecker, "reason", "")
            self.spellcheckAction.setToolTip("Verificação ortográfica indisponível. " + reason)

    def on_size_text(self, text: str) -> None:
        try:
            self.set_font_size(float(text.replace(",", ".")))
        except ValueError:
            pass

    def sync_format_controls(self, charFormat: QTextCharFormat) -> None:
        """Atualiza os botões conforme a formatação onde está o cursor."""
        currentFont = charFormat.font()
        self.boldAction.setChecked(currentFont.bold())
        self.italicAction.setChecked(currentFont.italic())
        self.underlineAction.setChecked(currentFont.underline())
        self.strikeoutAction.setChecked(currentFont.strikeOut())

        self.fontCombo.blockSignals(True)
        self.fontCombo.setCurrentFont(currentFont)
        self.fontCombo.blockSignals(False)

        fontSize = charFormat.fontPointSize() or currentFont.pointSizeF()
        if fontSize > 0:
            self.sizeCombo.setCurrentText(f"{fontSize:g}")

    def sync_alignment_controls(self) -> None:
        alignment = self.textEdit.alignment()
        if alignment & Qt.AlignmentFlag.AlignHCenter:
            self.alignCenterAction.setChecked(True)
        elif alignment & Qt.AlignmentFlag.AlignRight:
            self.alignRightAction.setChecked(True)
        elif alignment & Qt.AlignmentFlag.AlignJustify:
            self.alignJustifyAction.setChecked(True)
        else:
            self.alignLeftAction.setChecked(True)
