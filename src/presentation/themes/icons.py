"""Ícones vetoriais desenhados na cor do tema atual (estilo dos editores de código)."""
from __future__ import annotations

from PySide6.QtCore import QByteArray, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QIconEngine, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer

# Traços em uma grade 24x24; "currentColor" é trocado pela cor do tema na hora de desenhar.
iconPaths = {
    "files": '<path d="M15 3H8a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V7z"/><path d="M15 3v4h4"/>'
             '<path d="M3 8v11a2 2 0 0 0 2 2h9"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "folder-open": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v1"/>'
                   '<path d="M3 17l2.5-6.5A1.5 1.5 0 0 1 7 9.5h13.5l-2.8 8a1.5 1.5 0 0 1-1.4 1H5a2 2 0 0 1-2-2z"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
    "file-text": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>'
                 '<path d="M9 13h6M9 17h6"/>',
    "file-plus": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>'
                 '<path d="M12 11v6M9 14h6"/>',
    "book": '<path d="M3 5.5A1.5 1.5 0 0 1 4.5 4H9a3 3 0 0 1 3 3v13a2.5 2.5 0 0 0-2.5-2.5H4.5A1.5 1.5 0 0 1 3 16z"/>'
            '<path d="M21 5.5A1.5 1.5 0 0 0 19.5 4H15a3 3 0 0 0-3 3v13a2.5 2.5 0 0 1 2.5-2.5h5A1.5 1.5 0 0 0 21 16z"/>',
    "save": '<path d="M5 3h11l3 3v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M7 3v5h8V3"/>'
            '<path d="M7 21v-7h10v7"/>',
    "theme": '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor"/>',
    "settings": '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>'
                '<circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
    "collapse": '<path d="M8 4l4 4 4-4M8 20l4-4 4 4M4 12h16"/>',
    "align-left": '<path d="M4 6h16M4 10h10M4 14h16M4 18h10"/>',
    "align-center": '<path d="M4 6h16M7 10h10M4 14h16M7 18h10"/>',
    "align-right": '<path d="M4 6h16M10 10h10M4 14h16M10 18h10"/>',
    "align-justify": '<path d="M4 6h16M4 10h16M4 14h16M4 18h16"/>',
    "spellcheck": '<path d="M4 15l3.5-9 3.5 9M5.3 12h4.4"/><path d="M13 15l3 3 5-7"/>',
    "close": '<path d="M7 7l10 10M17 7L7 17"/>',
    "more": '<path d="M6 7l5 5-5 5M13 7l5 5-5 5"/>',
}

# Cores fixas por tipo de arquivo, como nos temas de ícones dos editores de código.
fileTypeColors = {
    ".pdf": "#e5484d",
    ".html": "#e37933",
    ".htm": "#e37933",
    ".md": "#519aba",
    ".txt": "#8a8a8a",
}


def svg_markup(name: str, color: str) -> bytes:
    body = iconPaths[name].replace("currentColor", color)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="'
        f'{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    ).encode()


class ThemedIconEngine(QIconEngine):
    """Redesenha o ícone a cada pintura: acompanha a troca de tema sem recriar os botões."""

    def __init__(self, name: str, fixedColor: str | None = None) -> None:
        super().__init__()
        self.name = name
        self.fixedColor = fixedColor

    def color_for(self, mode: QIcon.Mode, state: QIcon.State) -> str:
        palette = QGuiApplication.palette()
        if mode == QIcon.Mode.Disabled:
            return palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText).name()
        if self.fixedColor:
            return self.fixedColor
        if state == QIcon.State.On or mode == QIcon.Mode.Active:
            return palette.color(QPalette.ColorRole.WindowText).name()
        # Ícones em repouso ficam um pouco apagados, como na barra de atividades do VS Code.
        return palette.color(QPalette.ColorRole.PlaceholderText).name()

    def paint(self, painter: QPainter, rect: QRect, mode: QIcon.Mode, state: QIcon.State) -> None:
        renderer = QSvgRenderer(QByteArray(svg_markup(self.name, self.color_for(mode, state))))
        renderer.render(painter, QRectF(rect))

    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        pixmap = QPixmap(size)
        pixmap.fill(QColor(Qt.GlobalColor.transparent))
        painter = QPainter(pixmap)
        self.paint(painter, QRect(0, 0, size.width(), size.height()), mode, state)
        painter.end()
        return pixmap

    def clone(self) -> QIconEngine:
        return ThemedIconEngine(self.name, self.fixedColor)


def themed_icon(name: str, fixedColor: str | None = None) -> QIcon:
    return QIcon(ThemedIconEngine(name, fixedColor))


def file_type_icon(suffix: str) -> QIcon:
    suffix = suffix.lower()
    iconName = "book" if suffix == ".pdf" else "file-text" if suffix in fileTypeColors else "file"
    return themed_icon(iconName, fileTypeColors.get(suffix))
