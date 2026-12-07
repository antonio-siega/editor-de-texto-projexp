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


def test_new_window_starts_with_unmodified_document(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    editor = window.editor_integration.editor
    assert not editor.is_modified()
    editor.set_default_font("Times New Roman", 14)
    assert not editor.is_modified()
    assert "●" not in editor.tabLabel.text()
    window.close()


def test_explorer_opens_text_files_in_editor(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    notesPath = tmp_path / "notas.md"
    notesPath.write_text("# Notas\n", encoding="utf-8")

    window.interface_integration.explorer.document_open_requested.emit(str(notesPath))
    integration = window.editor_integration
    assert integration.controller.document.path == notesPath
    assert integration.controller.document.is_plain_text
    assert integration.editor.get_plain_text() == "# Notas\n"
    window.close()


def test_plain_text_does_not_inherit_previous_formatting(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    editor = window.editor_integration.editor
    editor.set_html("<h1>Título em negrito</h1>")
    editor.set_plain_text("texto simples")
    charFormat = editor.textEdit.document().firstBlock().begin().fragment().charFormat()
    assert not charFormat.font().bold()
    assert charFormat.fontPointSize() in (0, editor.plainTextFont.pointSizeF())
    window.close()


def test_code_files_get_syntax_colors(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    scriptPath = tmp_path / "analise.py"
    scriptPath.write_text("def media(valores):\n    return sum(valores)\n", encoding="utf-8")

    window.interface_integration.explorer.document_open_requested.emit(str(scriptPath))
    editor = window.editor_integration.editor
    assert editor.textEdit.highlighter.language is not None
    firstBlock = editor.textEdit.document().firstBlock()
    coloredRanges = {(item.start, item.length) for item in firstBlock.layout().formats()}
    assert (0, 3) in coloredRanges  # "def"

    # Um documento HTML aberto depois não mantém as cores de código.
    editor.set_html("<p>Texto</p>")
    assert editor.textEdit.highlighter.language is None
    window.close()


def test_line_numbers_do_not_cover_text_before_window_is_shown(tmp_path: Path):
    app = get_app()
    window = build_main_window(app, JsonSettingsRepository(tmp_path / "settings.json"))
    textEdit = window.editor_integration.editor.textEdit
    # Antes de a janela aparecer, a margem já precisa reservar a coluna inteira.
    assert textEdit.viewportMargins().left() >= textEdit.lineNumberArea.area_width()
    window.close()
