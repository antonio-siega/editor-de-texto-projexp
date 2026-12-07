"""Barra de status com contagem de palavras, página do PDF e zoom."""
from __future__ import annotations

from PySide6.QtWidgets import QLabel, QStatusBar, QWidget

messageTimeout = 5000


class StatusBarWidget(QStatusBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizeGripEnabled(False)
        self.wordsLabel = QLabel("")
        self.pdfLabel = QLabel("")
        self.documentLabel = QLabel("")
        self.addPermanentWidget(self.pdfLabel)
        self.addPermanentWidget(self.wordsLabel)
        self.addPermanentWidget(self.documentLabel)

    def show_message(self, text: str, timeout: int = messageTimeout) -> None:
        self.showMessage(text, timeout)

    def set_document_info(self, isPlainText: bool) -> None:
        """Codificação e tipo do documento, como no canto da barra de status dos editores de código."""
        self.documentLabel.setText("UTF-8    " + ("Texto simples" if isPlainText else "HTML"))

    def set_word_count(self, wordCount: int) -> None:
        self.wordsLabel.setText(f"{wordCount} palavra" + ("" if wordCount == 1 else "s"))

    def set_pdf_state(self, page: int, pageCount: int, zoom: float, isModified: bool) -> None:
        modifiedMark = " - anotações não salvas" if isModified else ""
        self.pdfLabel.setText(f"PDF: pág. {page}/{pageCount} - {round(zoom * 100)}%{modifiedMark}")

    def clear_pdf_state(self) -> None:
        self.pdfLabel.setText("")
