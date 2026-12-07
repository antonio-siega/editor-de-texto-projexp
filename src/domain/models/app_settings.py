"""Preferências do usuário, gravadas em JSON."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any

settingsVersion = 1
validThemes = ("light", "dark")


@dataclass(slots=True)
class AppSettings:
    version: int = settingsVersion
    theme: str = "light"
    workspace_path: str | None = None
    default_font_family: str = "Arial"
    default_font_size: int = 12
    spell_language: str = "pt_BR"
    spellcheck_enabled: bool = True
    show_line_numbers: bool = True
    last_document_path: str | None = None
    window_geometry: dict | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppSettings":
        """Cria a partir do JSON, ignorando chaves desconhecidas e valores de tipo errado."""
        defaults = cls()
        values = {}
        for settingField in fields(cls):
            if settingField.name in data and is_valid_value(
                getattr(defaults, settingField.name), data[settingField.name], settingField.name
            ):
                values[settingField.name] = data[settingField.name]
        settings = cls(**values)
        settings.version = settingsVersion
        return settings


def is_valid_value(defaultValue: Any, value: Any, name: str) -> bool:
    if name == "theme":
        return value in validThemes
    if name in ("workspace_path", "last_document_path"):
        return value is None or isinstance(value, str)
    if name == "window_geometry":
        return value is None or isinstance(value, dict)
    if name == "default_font_size":
        return isinstance(value, int) and not isinstance(value, bool) and 6 <= value <= 96
    if isinstance(defaultValue, bool):
        return isinstance(value, bool)
    return isinstance(value, type(defaultValue)) and not isinstance(value, bool)
