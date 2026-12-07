import json
from pathlib import Path

import pytest

from domain.interfaces.settings_repository import SettingsError
from domain.models.app_settings import AppSettings
from infrastructure.filesystem.file_system_service import FileSystemService
from infrastructure.persistence.json_settings_repository import JsonSettingsRepository


def test_from_dict_ignores_unknown_keys_and_invalid_values():
    settings = AppSettings.from_dict({
        "theme": "neon", "default_font_size": "grande", "spellcheck_enabled": False,
        "workspace_path": "/docs", "chave_nova": 1, "version": 99,
    })
    assert settings.theme == "light"
    assert settings.default_font_size == 12
    assert settings.spellcheck_enabled is False
    assert settings.workspace_path == "/docs"
    assert settings.version == 1


def test_json_repository_defaults_save_and_load(tmp_path: Path):
    repository = JsonSettingsRepository(tmp_path / "config" / "settings.json")
    assert repository.load() == AppSettings()
    repository.save(AppSettings(theme="dark", default_font_family="Times New Roman"))
    loaded = repository.load()
    assert loaded.theme == "dark"
    assert json.loads(repository.path.read_text("utf-8"))["version"] == 1


def test_invalid_json_raises_settings_error_and_keeps_backup(tmp_path: Path):
    path = tmp_path / "settings.json"
    path.write_text("{isso não é json", encoding="utf-8")
    with pytest.raises(SettingsError):
        JsonSettingsRepository(path).load()
    assert path.with_suffix(".json.invalido").exists()


def test_file_system_service_lists_only_pdfs(tmp_path: Path):
    for name in ["b.pdf", "A.PDF", "notas.html"]:
        (tmp_path / name).write_bytes(b"x")
    (tmp_path / "pasta.pdf").mkdir()
    service = FileSystemService()
    assert [path.name for path in service.list_pdfs(tmp_path)] == ["A.PDF", "b.pdf"]
    assert service.is_valid_folder(tmp_path)
    assert not service.is_valid_folder(tmp_path / "nao_existe")
    assert not service.is_valid_folder(None)
