from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from application.app_controller import AppController  # noqa: E402
from application.settings_controller import SettingsController  # noqa: E402
from infrastructure.filesystem.file_system_service import FileSystemService  # noqa: E402
from infrastructure.persistence.json_settings_repository import JsonSettingsRepository  # noqa: E402


def make_controllers(tmp_path: Path):
    settingsController = SettingsController(JsonSettingsRepository(tmp_path / "settings.json"))
    settingsController.load_settings()
    return settingsController, AppController(settingsController, FileSystemService())


def test_update_setting_validates_and_emits(tmp_path: Path):
    settingsController, _app = make_controllers(tmp_path)
    changes = []
    settingsController.settings_changed.connect(changes.append)
    settingsController.update_setting("theme", "dark")
    assert len(changes) == 1
    with pytest.raises(ValueError):
        settingsController.update_setting("theme", "neon")
    with pytest.raises(KeyError):
        settingsController.update_setting("nao_existe", 1)


def test_invalid_json_loads_defaults_with_warning(tmp_path: Path):
    (tmp_path / "settings.json").write_text("[]", encoding="utf-8")
    settingsController, _app = make_controllers(tmp_path)
    assert settingsController.get_settings().theme == "light"
    assert settingsController.loadWarning


def test_workspace_and_last_document(tmp_path: Path):
    settingsController, app = make_controllers(tmp_path)
    workspace = tmp_path / "artigos"
    workspace.mkdir()
    (workspace / "artigo.pdf").write_bytes(b"x")
    failures = []
    app.operation_failed.connect(failures.append)

    assert app.set_workspace(workspace)
    assert app.workspace_pdfs() == [workspace / "artigo.pdf"]
    assert not app.set_workspace(tmp_path / "sumiu")
    assert failures

    document = tmp_path / "tcc.html"
    document.write_text("<p>x</p>", encoding="utf-8")
    app.remember_document(document)
    reloaded = SettingsController(JsonSettingsRepository(tmp_path / "settings.json"))
    reloaded.load_settings()
    assert reloaded.get_settings().workspace_path == str(workspace)
    assert AppController(reloaded, FileSystemService()).document_to_reopen() == document
