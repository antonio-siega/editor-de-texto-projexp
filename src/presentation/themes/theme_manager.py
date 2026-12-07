"""Aplica os temas claro e escuro (paleta do Qt e folha de estilo .qss).

As cores de cada tema ficam em themeColors e preenchem tanto a paleta do Qt
quanto o modelo theme.qss: os dois temas compartilham a mesma folha de estilo.
"""
from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

logger = logging.getLogger(__name__)

themeNames = {"light": "Claro", "dark": "Escuro"}
interfaceFontFamilies = ("Segoe UI", "SF Pro Text", "Inter", "Ubuntu", "Cantarell")
interfaceFontSize = 9

# Inspirado nos temas "Modern" claro e escuro dos editores de código.
# As paletas são explícitas para não herdar o modo claro/escuro do sistema:
# com o Windows no modo escuro, o tema claro ficava com texto claro sobre fundo claro.
themeColors = {
    "light": {
        "window": "#f8f8f8", "base": "#ffffff", "alternate": "#f3f3f3", "border": "#e5e5e5",
        "text": "#3b3b3b", "textStrong": "#1f1f1f", "muted": "#767676", "disabled": "#a8a8a8",
        "accent": "#005fb8", "accentHover": "#0258a8", "accentText": "#ffffff",
        "hover": "#ececec", "selection": "#dce7f5", "selectionText": "#1f1f1f",
        "inputBackground": "#ffffff", "inputBorder": "#cecece",
        "buttonBackground": "#f3f3f3", "buttonHover": "#e7e7e7",
        "toolTip": "#ffffff", "scrollHandle": "rgba(100, 100, 100, 0.30)",
        "editorSelection": "#add6ff",
    },
    "dark": {
        "window": "#181818", "base": "#1f1f1f", "alternate": "#252526", "border": "#2b2b2b",
        "text": "#cccccc", "textStrong": "#e6e6e6", "muted": "#9d9d9d", "disabled": "#5f5f5f",
        "accent": "#0078d4", "accentHover": "#026ec1", "accentText": "#ffffff",
        "hover": "#2a2d2e", "selection": "#04395e", "selectionText": "#ffffff",
        "inputBackground": "#313131", "inputBorder": "#3c3c3c",
        "buttonBackground": "#313131", "buttonHover": "#3c3c3c",
        "toolTip": "#202020", "scrollHandle": "rgba(121, 121, 121, 0.40)",
        "editorSelection": "#264f78",
    },
}


# Cores do realce de sintaxe (arquivos de código e Markdown), por tipo de trecho.
syntaxColors = {
    "light": {
        "keyword": "#0000ff", "control": "#af00db", "constant": "#0000ff", "type": "#267f99",
        "function": "#795e26", "string": "#a31515", "number": "#098658", "comment": "#008000",
        "decorator": "#795e26", "tag": "#800000", "attribute": "#e50000", "property": "#0451a5",
        "heading": "#0451a5", "emphasis": "#1f1f1f", "code": "#a31515", "link": "#006ab1",
    },
    "dark": {
        "keyword": "#569cd6", "control": "#c586c0", "constant": "#569cd6", "type": "#4ec9b0",
        "function": "#dcdcaa", "string": "#ce9178", "number": "#b5cea8", "comment": "#6a9955",
        "decorator": "#dcdcaa", "tag": "#569cd6", "attribute": "#9cdcfe", "property": "#9cdcfe",
        "heading": "#569cd6", "emphasis": "#e6e6e6", "code": "#ce9178", "link": "#3794ff",
    },
}


def themes_dir() -> Path:
    bundleRoot = getattr(sys, "_MEIPASS", None)
    if bundleRoot:
        return Path(bundleRoot) / "presentation" / "themes"
    return Path(__file__).resolve().parent


def create_palette(themeName: str) -> QPalette:
    colors = {name: QColor(value) for name, value in themeColors[themeName].items() if value.startswith("#")}
    role = QPalette.ColorRole
    palette = QPalette()
    for paletteRole, colorName in (
        (role.Window, "window"),
        (role.WindowText, "text"),
        (role.Base, "base"),
        (role.AlternateBase, "alternate"),
        (role.ToolTipBase, "toolTip"),
        (role.ToolTipText, "text"),
        (role.PlaceholderText, "muted"),
        (role.Text, "textStrong"),
        (role.Button, "buttonBackground"),
        (role.ButtonText, "text"),
        (role.BrightText, "accentText"),
        (role.Link, "accent"),
        (role.Highlight, "accent"),
        (role.HighlightedText, "accentText"),
        (role.Mid, "border"),
        (role.Midlight, "border"),
        (role.Light, "base"),
        (role.Dark, "inputBorder"),
    ):
        palette.setColor(paletteRole, colors[colorName])
    for disabledRole in (role.Text, role.ButtonText, role.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, disabledRole, colors["disabled"])
    return palette


def render_style_sheet(template: str, themeName: str) -> str:
    """Troca @nome@ pelas cores do tema; @THEMES_DIR@ vira o caminho absoluto dos temas."""
    values = dict(themeColors[themeName], THEMES_DIR=themes_dir().as_posix())
    withoutComments = re.sub(r"/\*.*?\*/", "", template, flags=re.DOTALL)
    return re.sub(r"@(\w+)@", lambda match: values[match.group(1)], withoutComments)


class ThemeManager(QObject):
    theme_changed = Signal(str)

    def __init__(self, application: QApplication) -> None:
        super().__init__(application)
        self.application = application
        self.currentTheme = "light"
        fusionStyle = QStyleFactory.create("Fusion")
        if fusionStyle is not None:
            application.setStyle(fusionStyle)
        self.apply_interface_font()
        try:
            self.styleTemplate = (themes_dir() / "theme.qss").read_text(encoding="utf-8")
        except OSError as error:
            logger.warning("Folha de estilo não encontrada: %s", error)
            self.styleTemplate = ""

    def apply_interface_font(self) -> None:
        availableFamilies = set(QFontDatabase.families())
        for family in interfaceFontFamilies:
            if family in availableFamilies:
                self.application.setFont(QFont(family, interfaceFontSize))
                return

    def apply(self, themeName: str) -> None:
        if themeName not in themeNames:
            themeName = "light"
        self.apply_color_scheme(themeName)
        self.application.setPalette(create_palette(themeName))
        self.application.setStyleSheet(render_style_sheet(self.styleTemplate, themeName))
        self.currentTheme = themeName
        self.theme_changed.emit(themeName)

    def apply_color_scheme(self, themeName: str) -> None:
        """Avisa o Qt (6.8+) do esquema escolhido, para menus e diálogos seguirem o tema do app."""
        styleHints = self.application.styleHints()
        if hasattr(styleHints, "setColorScheme"):
            colorScheme = Qt.ColorScheme.Dark if themeName == "dark" else Qt.ColorScheme.Light
            styleHints.setColorScheme(colorScheme)

    def toggle(self) -> str:
        self.apply("dark" if self.currentTheme == "light" else "light")
        return self.currentTheme
