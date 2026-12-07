from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from application.document_controller import DocumentController  # noqa: E402
from domain.models.document import Document  # noqa: E402
from infrastructure.persistence.html_document_repository import HtmlDocumentRepository  # noqa: E402


def make_controller():
    controller = DocumentController(HtmlDocumentRepository())
    events = {"loaded": [], "saved": [], "failed": []}
    controller.document_loaded.connect(events["loaded"].append)
    controller.document_saved.connect(events["saved"].append)
    controller.operation_failed.connect(events["failed"].append)
    return controller, events


def test_save_as_adds_html_extension_and_clears_modified(tmp_path: Path):
    controller, events = make_controller()
    document = controller.document
    document.html_content = "<p>Resumo</p>"
    controller.mark_modified(document)

    savedPath = controller.save_document_as(document, tmp_path / "resumo")
    assert savedPath.name == "resumo.html"
    assert document.path == savedPath
    assert not document.is_modified
    assert events["saved"] == [str(savedPath)]


def test_save_without_path_reports_error():
    controller, events = make_controller()
    assert controller.save_document(Document()) is None
    assert events["failed"]


def test_open_missing_file_reports_error(tmp_path: Path):
    controller, events = make_controller()
    assert controller.open_document(tmp_path / "sumiu.html") is None
    assert "não encontrado" in events["failed"][0]


def test_open_and_new_emit_document_loaded(tmp_path: Path):
    controller, events = make_controller()
    path = tmp_path / "texto.html"
    path.write_text("<p>oi</p>", encoding="utf-8")
    controller.open_document(path)
    controller.new_document()
    assert [document.title for document in events["loaded"]] == ["texto.html", "Sem título"]


def test_failed_save_keeps_document_modified(tmp_path: Path):
    controller, _events = make_controller()
    blockingFile = tmp_path / "arquivo"
    blockingFile.write_text("x")
    document = controller.document
    controller.mark_modified(document)
    assert controller.save_document_as(document, blockingFile / "doc.html") is None
    assert document.is_modified


def test_plain_text_save_as_keeps_extension(tmp_path: Path):
    controller, _events = make_controller()
    document = Document(html_content="linha\n", content_format="text")
    assert controller.save_document_as(document, tmp_path / "notas.md").name == "notas.md"
    assert controller.save_document_as(document, tmp_path / "rascunho").name == "rascunho.txt"
    assert (tmp_path / "notas.md").read_text(encoding="utf-8") == "linha\n"
