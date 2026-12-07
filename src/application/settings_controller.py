"""Leitura, alteração e gravação das preferências do usuário."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from domain.interfaces.settings_repository import SettingsError, SettingsRepository, SettingsSaveError
from domain.models.app_settings import AppSettings, is_valid_value


class SettingsController(QObject):
    settings_changed = Signal(object)   # AppSettings
    operation_failed = Signal(str)

    def __init__(self, repository: SettingsRepository, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.settings = AppSettings()
        self.loadWarning: str | None = None

    def load_settings(self) -> AppSettings:
        """Carrega o JSON; se estiver inválido, usa os padrões sem impedir a inicialização."""
        try:
            self.settings = self.repository.load()
            self.loadWarning = None
        except SettingsError as error:
            self.settings = AppSettings()
            self.loadWarning = str(error)
        return self.settings

    def get_settings(self) -> AppSettings:
        return self.settings

    def update_setting(self, key: str, value: Any) -> None:
        if not hasattr(self.settings, key) or key == "version":
            raise KeyError(f"Configuração desconhecida: {key}")
        if not is_valid_value(getattr(AppSettings(), key), value, key):
            raise ValueError(f"Valor inválido para {key}: {value!r}")
        if getattr(self.settings, key) == value:
            return
        setattr(self.settings, key, value)
        self.settings_changed.emit(self.settings)

    def save_settings(self) -> bool:
        try:
            self.repository.save(self.settings)
            return True
        except SettingsSaveError as error:
            self.operation_failed.emit(str(error))
            return False
