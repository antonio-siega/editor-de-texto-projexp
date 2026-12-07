"""Contrato de persistência das configurações."""
from __future__ import annotations

from typing import Protocol

from domain.models.app_settings import AppSettings


class SettingsError(Exception):
    """Arquivo de configurações inválido; a aplicação segue com os padrões."""


class SettingsSaveError(Exception):
    """Não foi possível gravar as configurações."""


class SettingsRepository(Protocol):
    def load(self) -> AppSettings:
        """Devolve os padrões se o arquivo não existir; lança SettingsError se estiver inválido."""
        ...

    def save(self, settings: AppSettings) -> None:
        ...
