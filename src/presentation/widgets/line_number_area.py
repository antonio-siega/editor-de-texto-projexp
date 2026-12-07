"""Coluna de números de linha à esquerda do editor, como nos editores de código.

Cada parágrafo do QTextDocument conta como uma linha (igual ao VS Code com
quebra automática de linha): um parágrafo longo quebrado na tela mantém um
único número.
"""
from __future__ import annotations

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import QTextEdit, QWidget

gutterPadding = 14
minimumDigits = 2


class LineNumberArea(QWidget):
    def __init__(self, textEdit: QTextEdit) -> None:
        super().__init__(textEdit)
        self.textEdit = textEdit
        self.setObjectName("lineNumberArea")
        document = textEdit.document()
        document.blockCountChanged.connect(self.on_block_count_changed)
        document.documentLayout().documentSizeChanged.connect(self.update)
        textEdit.verticalScrollBar().valueChanged.connect(self.update)
        textEdit.cursorPositionChanged.connect(self.update)

    def area_width(self) -> int:
        digits = max(minimumDigits, len(str(self.textEdit.document().blockCount())))
        return gutterPadding * 2 + self.textEdit.fontMetrics().horizontalAdvance("9") * digits

    def on_block_count_changed(self, _blockCount: int) -> None:
        # A largura só muda quando o número de dígitos muda (ex.: da linha 99 para a 100).
        if not self.isHidden() and self.width() != self.area_width():
            self.textEdit.update_viewport_margins()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        palette = self.palette()
        painter.fillRect(event.rect(), palette.color(QPalette.ColorRole.Base))

        textEdit = self.textEdit
        document = textEdit.document()
        documentLayout = document.documentLayout()
        # Converte coordenadas do documento para as desta coluna.
        offsetY = textEdit.viewport().y() - self.y() - textEdit.verticalScrollBar().value()
        currentBlockNumber = textEdit.textCursor().blockNumber()
        mutedColor = palette.color(QPalette.ColorRole.PlaceholderText)
        currentColor = palette.color(QPalette.ColorRole.Text)
        painter.setFont(textEdit.font())

        block = document.firstBlock()
        while block.isValid():
            blockRect = documentLayout.blockBoundingRect(block)
            top = int(blockRect.top()) + offsetY
            if top > event.rect().bottom():
                break
            if block.isVisible() and top + blockRect.height() >= event.rect().top():
                # Alinha o número com a primeira linha do parágrafo, não com o parágrafo todo.
                firstLine = block.layout().lineAt(0)
                lineTop = top + int(firstLine.y()) if firstLine.isValid() else top
                lineHeight = int(firstLine.height()) if firstLine.isValid() else int(blockRect.height())
                painter.setPen(currentColor if block.blockNumber() == currentBlockNumber else mutedColor)
                painter.drawText(
                    QRect(0, lineTop, self.width() - gutterPadding, lineHeight),
                    int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                    str(block.blockNumber() + 1),
                )
            block = block.next()
