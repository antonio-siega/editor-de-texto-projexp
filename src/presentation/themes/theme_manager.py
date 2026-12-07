"""Aplica os temas claro e escuro (paleta do Qt e folha de estilo .qss)."""
from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

logger = logging.getLogger(__name__)

themeNames = {"light": "Claro", "dark": "Escuro"}


def themes_dir() -> Path:
    bundleRoot = getattr(sys, "_MEIPASS", None)
    if bundleRoot:
        return Path(bundleRoot) / "presentation" / "themes"
    return Path(__file__).resolve().parent


def create_dark_palette() -> QPalette:
    palette = QPalette()
    windowColor, baseColor, textColor = QColor(37, 37, 38), QColor(30, 30, 30), QColor(224, 224, 224)
    disabledColor, accentColor = QColor(120, 120, 120), QColor(64, 132, 214)
    role = QPalette.ColorRole
    palette.setColor(role.Window, windowColor)
    palette.setColor(role.WindowText, textColor)
    palette.setColor(role.Base, baseColor)
    palette.setColor(role.AlternateBase, QColor(45, 45, 48))
    palette.setColor(role.ToolTipBase, QColor(50, 50, 52))
    palette.setColor(role.ToolTipText, textColor)
    palette.setColor(role.PlaceholderText, disabledColor)
    palette.setColor(role.Text, textColor)
    palette.setColor(role.Button, QColor(51, 51, 55))
    palette.setColor(role.ButtonText, textColor)
    palette.setColor(role.Link, accentColor)
    palette.setColor(role.Highlight, accentColor)
    palette.setColor(role.HighlightedText, QColor(255, 255, 255))
    for disabledRole in (role.Text, role.ButtonText, role.WindowText):
        palette.setColor(QPalette.ColorGroup.Disabled, disabledRole, disabledColor)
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
        self.lightPalette = QPalette(application.style().standardPalette())

    def apply(self, themeName: str) -> None:
        if themeName not in themeNames:
            themeName = "light"
        self.application.setPalette(create_dark_palette() if themeName == "dark" else self.lightPalette)
        styleFile = themes_dir() / f"{themeName}.qss"
        try:
            self.application.setStyleSheet(styleFile.read_text(encoding="utf-8"))
        except OSError as error:
            logger.warning("Folha de estilo não encontrada: %s", error)
            self.application.setStyleSheet("")
        self.currentTheme = themeName
        self.theme_changed.emit(themeName)

    def toggle(self) -> str:
        self.apply("dark" if self.currentTheme == "light" else "light")
        return self.currentTheme
