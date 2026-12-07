"""Diálogo de preferências."""
from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from domain.models.app_settings import AppSettings
from presentation.themes.theme_manager import themeNames


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, availableLanguages: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Configurações")
        self.setMinimumWidth(440)

        self.themeCombo = QComboBox()
        for themeKey, themeLabel in themeNames.items():
            self.themeCombo.addItem(themeLabel, themeKey)
        self.themeCombo.setCurrentIndex(max(0, self.themeCombo.findData(settings.theme)))

        self.workspaceEdit = QLineEdit(settings.workspace_path or "")
        self.workspaceEdit.setPlaceholderText("Nenhuma")
        browseButton = QPushButton("Procurar...")
        browseButton.clicked.connect(self.browse_workspace)
        workspaceRow = QHBoxLayout()
        workspaceRow.addWidget(self.workspaceEdit, 1)
        workspaceRow.addWidget(browseButton)

        self.fontCombo = QFontComboBox()
        # Lista para escolher, sem precisar digitar o nome da fonte.
        self.fontCombo.setEditable(False)
        self.fontCombo.setMaxVisibleItems(14)
        self.fontCombo.setCurrentFont(QFont(settings.default_font_family))
        self.fontSizeSpin = QSpinBox()
        self.fontSizeSpin.setRange(6, 96)
        self.fontSizeSpin.setValue(settings.default_font_size)

        self.spellcheckCheck = QCheckBox("Ativar verificação ortográfica")
        self.spellcheckCheck.setChecked(settings.spellcheck_enabled)
        self.lineNumbersCheck = QCheckBox("Mostrar números de linha")
        self.lineNumbersCheck.setChecked(settings.show_line_numbers)
        self.languageCombo = QComboBox()
        self.languageCombo.addItems(sorted(set(availableLanguages) | {settings.spell_language}))
        self.languageCombo.setCurrentText(settings.spell_language)
        if not availableLanguages:
            self.languageCombo.setToolTip("Nenhum dicionário encontrado em src/resources/dictionaries.")

        form = QFormLayout()
        form.addRow("Tema:", self.themeCombo)
        form.addRow("Pasta de trabalho:", workspaceRow)
        form.addRow("Fonte padrão:", self.fontCombo)
        form.addRow("Tamanho padrão:", self.fontSizeSpin)
        form.addRow("", self.lineNumbersCheck)
        form.addRow("", self.spellcheckCheck)
        form.addRow("Idioma do dicionário:", self.languageCombo)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def browse_workspace(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Escolher pasta de trabalho", self.workspaceEdit.text())
        if folder:
            self.workspaceEdit.setText(folder)

    def changed_values(self) -> dict:
        """Valores escolhidos, com as mesmas chaves de AppSettings."""
        return {
            "theme": self.themeCombo.currentData(),
            "workspace_path": self.workspaceEdit.text().strip() or None,
            "default_font_family": self.fontCombo.currentFont().family(),
            "default_font_size": self.fontSizeSpin.value(),
            "spellcheck_enabled": self.spellcheckCheck.isChecked(),
            "show_line_numbers": self.lineNumbersCheck.isChecked(),
            "spell_language": self.languageCombo.currentText(),
        }
