"""Monta a janela completa em modo offscreen (sem abrir janela na tela)."""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
pytest.importorskip("pymupdf")

from infrastructure.persistence.json_settings_repository import JsonSettingsRepository  # noqa: E402
from main import build_main_window  # noqa: E402
from presentation.widgets.editor_widget import EditorWidget  # noqa: E402
from presentation.widgets.file_explorer_widget import FileExplorerWidget  # noqa: E402
from presentation.widgets.pdf_viewer_widget import PDFViewerWidget  # noqa: E402


def get_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_window_has_all_modules_and_saves_settings(tmp_path: Path):
    app = get_app()
    repository = JsonSettingsRepository(tmp_path / "settings.json")
    window = build_main_window(app, repository)

    assert isinstance(window.mainSplitter.widget(window.explorerIndex), FileExplorerWidget)
    assert isinstance(window.workAreaSplitter.widget(window.editorIndex), EditorWidget)
    assert isinstance(window.workAreaSplitter.widget(window.pdfViewerIndex), PDFViewerWidget)

    editor = window.editor_integration.editor
    editor.set_html("<p>Texto do TCC</p>")
    assert "Texto do TCC" in editor.get_html()
    assert not editor.is_modified()

    window.interface_integration.toggle_theme()
    assert repository.load().theme == "dark"

    workspace = tmp_path / "pdfs"
    workspace.mkdir()
    assert window.interface_integration.appController.set_workspace(workspace)
    assert repository.load().workspace_path == str(workspace)
    window.close()


def test_editor_saves_document_through_controller(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    integration = window.editor_integration
    integration.editor.set_html("<p>Resumo expandido</p>")
    integration.editor.set_modified(True)

    document = integration.sync_document()
    savedPath = integration.controller.save_document_as(document, tmp_path / "resumo")
    assert savedPath.read_text(encoding="utf-8").count("Resumo expandido") == 1
    window.close()
