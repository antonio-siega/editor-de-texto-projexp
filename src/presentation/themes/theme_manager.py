"""Aplica os temas claro e escuro (paleta do Qt e folha de estilo .qss)."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

logger = logging.getLogger(__name__)

themeNames = {"light": "Claro", "dark": "Escuro"}


def themes_dir() -> Path:
    bundleRoot = getattr(sys, "_MEIPASS", None)
    if bundleRoot:
        return Path(bundleRoot) / "presentation" / "themes"
    return Path(__file__).resolve().parent


# Cores de cada tema. As duas paletas são montadas explicitamente para não
# herdar o modo claro/escuro do sistema operacional: com o Windows no modo
# escuro, a paleta "padrão" do Qt é escura e o tema claro ficava com texto
# claro sobre fundo claro.
paletteColors = {
    "light": {
        "window": (243, 243, 243), "base": (255, 255, 255), "alternateBase": (245, 245, 245),
        "text": (30, 30, 30), "button": (255, 255, 255), "toolTipBase": (255, 255, 232),
        "disabled": (160, 160, 160), "accent": (74, 144, 217), "mid": (200, 200, 200),
        "light": (255, 255, 255), "dark": (160, 160, 160),
    },
    "dark": {
        "window": (37, 37, 38), "base": (30, 30, 30), "alternateBase": (45, 45, 48),
        "text": (224, 224, 224), "button": (51, 51, 55), "toolTipBase": (50, 50, 52),
        "disabled": (120, 120, 120), "accent": (64, 132, 214), "mid": (69, 69, 69),
        "light": (80, 80, 84), "dark": (20, 20, 20),
    },
}


def create_palette(themeName: str) -> QPalette:
    colors = {name: QColor(*rgb) for name, rgb in paletteColors[themeName].items()}
    role = QPalette.ColorRole
    palette = QPalette()
    for paletteRole, colorName in (
        (role.Window, "window"),
        (role.WindowText, "text"),
        (role.Base, "base"),
        (role.AlternateBase, "alternateBase"),
        (role.ToolTipBase, "toolTipBase"),
        (role.ToolTipText, "text"),
        (role.PlaceholderText, "disabled"),
        (role.Text, "text"),
        (role.Button, "button"),
        (role.ButtonText, "text"),
        (role.BrightText, "base"),
        (role.Link, "accent"),
        (role.Highlight, "accent"),
        (role.Mid, "mid"),
        (role.Midlight, "mid"),
        (role.Light, "light"),
        (role.Dark, "dark"),
    ):
        palette.setColor(paletteRole, colors[colorName])
    palette.setColor(role.HighlightedText, QColor(255, 255, 255))
    for disabledRole in (role.Text, role.ButtonText, role.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, disabledRole, colors["disabled"])
    return palette


class ThemeManager(QObject):
    theme_changed = Signal(str)

    def __init__(self, application: QApplication) -> None:
        super().__init__(application)
        self.application = application
        self.currentTheme = "light"
        fusionStyle = QStyleFactory.create("Fusion")
        if fusionStyle is not None:
            application.setStyle(fusionStyle)

    def apply(self, themeName: str) -> None:
        if themeName not in themeNames:
            themeName = "light"
        self.apply_color_scheme(themeName)
        self.application.setPalette(create_palette(themeName))
        styleFile = themes_dir() / f"{themeName}.qss"
        try:
            styleSheet = styleFile.read_text(encoding="utf-8")
            # url() no .qss é relativo à pasta atual do processo; usa o caminho absoluto dos temas.
            self.application.setStyleSheet(styleSheet.replace("@THEMES_DIR@", themes_dir().as_posix()))
        except OSError as error:
            logger.warning("Folha de estilo não encontrada: %s", error)
            self.application.setStyleSheet("")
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
