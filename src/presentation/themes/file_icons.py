"""Ícones coloridos e preenchidos para arquivos e pastas do explorador.

Desenho próprio, no estilo "flat" dos temas de ícones dos editores de código:
uma folha colorida por tipo de arquivo com um símbolo branco, e pastas
coloridas que mudam de forma quando abertas.
"""
from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

iconRenderSizes = (16, 20, 32, 48)

# Símbolos brancos desenhados na parte de baixo da folha (grade 24x24).
glyphs = {
    "lines": '<path d="M8 12.5h8M8 15.5h8M8 18.5h5"/>',
    "code": '<path d="M10 12l-3 3.2 3 3.2M14 12l3 3.2-3 3.2"/>',
    "braces": '<path d="M10 11.5c-1.6 0-1.6.9-1.6 1.9s-.2 1.8-1.2 1.8c1 0 1.2.8 1.2 1.8s0 1.9 1.6 1.9'
              'M14 11.5c1.6 0 1.6.9 1.6 1.9s.2 1.8 1.2 1.8c-1 0-1.2.8-1.2 1.8s0 1.9-1.6 1.9"/>',
    "hash": '<path d="M10 11.5l-.8 7.5M14.2 11.5l-.8 7.5M7.6 13.8h8.6M7.2 16.8h8.6"/>',
    "markdown": '<path d="M6.8 18.6v-6.4l2.6 3.2 2.6-3.2v6.4M15.6 12.2v6.2M13.6 16.4l2 2.1 2-2.1"/>',
    "letterP": '<path d="M9.2 19v-7.4h3.2a2.2 2.2 0 0 1 0 4.4H9.2"/>',
    "letterW": '<path d="M7 12l1.6 6.6 1.9-5 1.9 5 1.6-6.6"/>',
    "image": '<circle cx="9.3" cy="12.6" r="1.3" fill="#ffffff" stroke="none"/>'
             '<path d="M6.8 19l3.6-3.8 2.4 2.5 1.6-1.6 2.8 2.9z" fill="#ffffff" stroke="none"/>',
    "grid": '<path d="M7.5 11.5h9v7.5h-9zM7.5 15.2h9M12 11.5v7.5"/>',
    "zip": '<path d="M12 10.5v1.4M12 13.3v1.4M12 16.1v1.4"/><rect x="10.6" y="17.6" width="2.8" height="2.2" rx=".6"/>',
    "play": '<path d="M10 12v6.4l5.2-3.2z" fill="#ffffff"/>',
    "none": "",
}

# extensão -> (cor da folha, símbolo, cor do símbolo)
fileTypes = {
    ".pdf": ("#e5484d", "letterP"),
    ".html": ("#e8743b", "code"),
    ".htm": ("#e8743b", "code"),
    ".md": ("#3d8fd6", "markdown"),
    ".txt": ("#8b97a8", "lines"),
    ".log": ("#8b97a8", "lines"),
    ".doc": ("#2f6fc4", "letterW"),
    ".docx": ("#2f6fc4", "letterW"),
    ".odt": ("#2f6fc4", "letterW"),
    ".rtf": ("#2f6fc4", "lines"),
    ".tex": ("#3c8d6e", "lines"),
    ".bib": ("#3c8d6e", "braces"),
    ".csv": ("#2e9e5b", "grid"),
    ".xlsx": ("#2e9e5b", "grid"),
    ".xls": ("#2e9e5b", "grid"),
    ".ods": ("#2e9e5b", "grid"),
    ".json": ("#d39b15", "braces"),
    ".py": ("#3572a5", "code"),
    ".js": ("#d8b60a", "code"),
    ".jsx": ("#20a4c8", "code"),
    ".ts": ("#3178c6", "code"),
    ".tsx": ("#20a4c8", "code"),
    ".css": ("#8e5bd6", "hash"),
    ".scss": ("#c6538c", "hash"),
    ".java": ("#d1603d", "code"),
    ".c": ("#5c6bc0", "code"),
    ".cpp": ("#5c6bc0", "code"),
    ".cs": ("#68217a", "code"),
    ".sql": ("#d08a2e", "grid"),
    ".xml": ("#e8743b", "code"),
    ".yml": ("#c2464f", "lines"),
    ".yaml": ("#c2464f", "lines"),
    ".toml": ("#9c6b4e", "lines"),
    ".ini": ("#7a8a99", "lines"),
    ".png": ("#2fa66a", "image"),
    ".jpg": ("#2fa66a", "image"),
    ".jpeg": ("#2fa66a", "image"),
    ".gif": ("#2fa66a", "image"),
    ".svg": ("#e0a106", "image"),
    ".webp": ("#2fa66a", "image"),
    ".ico": ("#2fa66a", "image"),
    ".mp4": ("#d64575", "play"),
    ".mp3": ("#d64575", "play"),
    ".zip": ("#a1774f", "zip"),
    ".rar": ("#a1774f", "zip"),
    ".7z": ("#a1774f", "zip"),
}
genericFileColor = "#8b97a8"

# Pastas com nomes conhecidos ganham cor própria; as demais usam a cor padrão.
defaultFolderColor = "#5f93d6"
folderColors = {
    "src": "#3fae6a", "source": "#3fae6a", "app": "#3fae6a",
    "docs": "#3d8fd6", "doc": "#3d8fd6", "documentos": "#3d8fd6",
    "referencias": "#e8743b", "references": "#e8743b", "bibliografia": "#e8743b",
    "capitulos": "#7b61d9", "chapters": "#7b61d9",
    "anotacoes": "#d8a514", "notas": "#d8a514", "notes": "#d8a514",
    "imagens": "#c65bb8", "images": "#c65bb8", "img": "#c65bb8", "assets": "#c65bb8", "public": "#c65bb8",
    "tests": "#1fa3a3", "testes": "#1fa3a3", "test": "#1fa3a3",
    "components": "#20a4c8", "lib": "#4f86c6", "hooks": "#20a4c8",
    "node_modules": "#6f9e3b", ".git": "#e0553b", ".github": "#4a5568", ".vscode": "#2f80c8",
    "build": "#8b97a8", "dist": "#8b97a8", ".next": "#4a5568",
}

pageShape = (
    '<path d="M6.2 2h8.3L20 7.5v12.3A2.2 2.2 0 0 1 17.8 22H6.2A2.2 2.2 0 0 1 4 19.8V4.2A2.2 2.2 0 0 1 6.2 2z" fill="{color}"/>'
    '<path d="M14.5 2v3.8a1.7 1.7 0 0 0 1.7 1.7H20z" fill="#ffffff" fill-opacity="0.45"/>'
)
closedFolderShape = (
    '<path d="M2.5 6.2A2.2 2.2 0 0 1 4.7 4h4.4l2.2 2.2h8a2.2 2.2 0 0 1 2.2 2.2v.6h-19z" fill="{dark}"/>'
    '<path d="M2.5 8.4h19v9.4a2.2 2.2 0 0 1-2.2 2.2H4.7a2.2 2.2 0 0 1-2.2-2.2z" fill="{color}"/>'
)
openFolderShape = (
    '<path d="M2.5 6.2A2.2 2.2 0 0 1 4.7 4h4.4l2.2 2.2h8a2.2 2.2 0 0 1 2.2 2.2V10h-19z" fill="{dark}"/>'
    '<path d="M5 10h17.2a1 1 0 0 1 .95 1.3l-2.2 7.1A2.2 2.2 0 0 1 18.85 20H4.4a1.9 1.9 0 0 1-1.82-2.45l1.5-5.2A3 3 0 0 1 5 10z" fill="{color}"/>'
)


def svg_document(body: str) -> bytes:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
        f'<g fill="none" stroke="#ffffff" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{body}</g>'
        "</svg>"
    ).encode()


def icon_from_svg(markup: bytes) -> QIcon:
    """Rasteriza em alguns tamanhos para ficar nítido em telas comuns e de alta densidade."""
    renderer = QSvgRenderer(QByteArray(markup))
    icon = QIcon()
    for size in iconRenderSizes:
        pixmap = QPixmap(size, size)
        pixmap.fill(QColor(Qt.GlobalColor.transparent))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter, QRectF(0, 0, size, size))
        painter.end()
        icon.addPixmap(pixmap)
    return icon


@lru_cache(maxsize=None)
def file_icon(suffix: str) -> QIcon:
    color, glyphName = fileTypes.get(suffix.lower(), (genericFileColor, "none"))
    # O símbolo vai dentro de um <g> com traço branco; formas preenchidas usam fill próprio.
    shape = pageShape.format(color=color).replace('<path d="M6.2', '<path stroke="none" d="M6.2', 1)
    shape = shape.replace('<path d="M14.5', '<path stroke="none" d="M14.5', 1)
    return icon_from_svg(svg_document(shape + glyphs[glyphName]))


@lru_cache(maxsize=None)
def folder_icon(folderName: str, isOpen: bool) -> QIcon:
    color = QColor(folderColors.get(folderName.lower(), defaultFolderColor))
    shape = (openFolderShape if isOpen else closedFolderShape).format(
        color=color.name(), dark=color.darker(135).name()
    )
    return icon_from_svg(svg_document(shape.replace("<path ", '<path stroke="none" ')))
