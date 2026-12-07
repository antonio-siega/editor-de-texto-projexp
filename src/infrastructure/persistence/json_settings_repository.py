"""Configurações gravadas em JSON na pasta de configuração do usuário."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from domain.interfaces.settings_repository import SettingsError, SettingsSaveError
from domain.models.app_settings import AppSettings
from infrastructure.filesystem.path_manager import settings_file


class JsonSettingsRepository:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else settings_file()

    def load(self) -> AppSettings:
        if not self.path.is_file():
            return AppSettings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            self.backup_invalid_file()
            raise SettingsError(f"Configurações inválidas; usando os padrões. ({error})") from error
        if not isinstance(data, dict):
            self.backup_invalid_file()
            raise SettingsError("Configurações inválidas; usando os padrões.")
        return AppSettings.from_dict(data)

    def save(self, settings: AppSettings) -> None:
        temporaryName = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fileDescriptor, temporaryName = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fileDescriptor, "w", encoding="utf-8") as file:
                json.dump(settings.to_dict(), file, indent=2, ensure_ascii=False)
            os.replace(temporaryName, self.path)
        except OSError as error:
            if temporaryName and os.path.exists(temporaryName):
                os.remove(temporaryName)
            raise SettingsSaveError(f"Não foi possível salvar as configurações: {error}") from error

    def backup_invalid_file(self) -> None:
        """Guarda uma cópia do arquivo inválido para não perder o conteúdo."""
        try:
            self.path.replace(self.path.with_suffix(".json.invalido"))
        except OSError:
            pass
