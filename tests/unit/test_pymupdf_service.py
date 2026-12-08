import stat
from pathlib import Path

import pymupdf
import pytest

from infrastructure.pdf.pymupdf_service import PdfSaveError, PyMuPdfService


def make_pdf(path: Path) -> None:
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)
    page.insert_text((72, 100), "Texto para teste de anotacao", fontsize=14)
    document.save(path)
    document.close()


def test_open_render_annotate_save_and_reopen(tmp_path: Path):
    pdf_path = tmp_path / "artigo.pdf"
    make_pdf(pdf_path)
    service = PyMuPdfService()
    session = service.open(pdf_path)

    assert service.page_count(session) == 1
    image = service.render_page(session, 0, 1.0)
    assert image.startswith(b"\x89PNG\r\n\x1a\n")

    page = session.document.load_page(0)
    text_rect = page.search_for("Texto para teste")
    assert text_rect
    service.add_highlight(session, 0, [tuple(text_rect[0])], (1.0, 0.9, 0.2))
    service.add_text_note(session, 0, (200, 200), "Revisar esta ideia")
    service.save(session)
    service.close(session)

    reopened = pymupdf.open(pdf_path)
    reopened_page = reopened[0]
    annotations = list(reopened_page.annots() or [])
    annotation_types = {annotation.type[1] for annotation in annotations}
    assert len(annotations) == 2
    assert annotation_types >= {"Highlight", "Text"}
    reopened.close()


def test_service_rejects_missing_file(tmp_path: Path):
    service = PyMuPdfService()
    try:
        service.open(tmp_path / "nao-existe.pdf")
    except Exception as exc:
        assert "não foi encontrado" in str(exc)
    else:
        raise AssertionError("Era esperado erro ao abrir arquivo inexistente")

def test_get_annotations_returns_saved_annotations(tmp_path: Path):
    pdf_path = tmp_path / "anotacoes.pdf"
    make_pdf(pdf_path)

    service = PyMuPdfService()
    session = service.open(pdf_path)

    page = session.document.load_page(0)
    text_rect = page.search_for("Texto para teste")

    service.add_highlight(
        session, 0, [tuple(text_rect[0])], (1.0, 0.9, 0.2)
    )
    service.add_text_note(
        session, 0, (200, 200), "Minha nota de teste"
    )

    service.save(session)

    annotations = service.get_annotations(session)

    assert len(annotations) == 2

    highlights = [
        item for item in annotations
        if item.kind.value == "HIGHLIGHT"
    ]

    notes = [
        item for item in annotations
        if item.kind.value == "TEXT_NOTE"
    ]

    assert len(highlights) == 1
    assert len(notes) == 1

    assert highlights[0].page_index == 0
    assert highlights[0].rects

    assert notes[0].page_index == 0
    assert notes[0].content == "Minha nota de teste"
    assert notes[0].point is not None

    service.close(session)


def test_get_page_text_returns_text_and_visual_coordinates(tmp_path: Path):
    pdf_path = tmp_path / "texto.pdf"
    make_pdf(pdf_path)

    service = PyMuPdfService()
    session = service.open(pdf_path)

    text_spans = service.get_page_text(session, 0)

    assert text_spans
    matching_span = next(
        span for span in text_spans if "Texto para teste" in span["text"]
    )
    assert matching_span["bbox"][0] >= 0
    assert matching_span["bbox"][2] > matching_span["bbox"][0]
    assert matching_span["bbox"][3] > matching_span["bbox"][1]
    assert matching_span["font"]
    assert matching_span["size"] > 0

    service.close(session)


def test_save_works_while_pdf_is_open_in_another_reader(tmp_path: Path):
    pdf_path = tmp_path / "aberto.pdf"
    make_pdf(pdf_path)
    service = PyMuPdfService()
    session = service.open(pdf_path)

    # Outro leitor mantém o arquivo aberto, o que impede substituí-lo no Windows.
    with open(pdf_path, "rb"):
        service.add_text_note(session, 0, (100, 100), "Primeira")
        service.save(session)
        service.add_text_note(session, 0, (150, 150), "Segunda")
        service.save(session)
    service.close(session)

    reopened = pymupdf.open(pdf_path)
    assert len(list(reopened[0].annots() or [])) == 2
    reopened.close()


def test_save_read_only_pdf_reports_permission_problem(tmp_path: Path):
    pdf_path = tmp_path / "somente-leitura.pdf"
    make_pdf(pdf_path)
    service = PyMuPdfService()
    session = service.open(pdf_path)
    service.add_text_note(session, 0, (100, 100), "Nota")
    pdf_path.chmod(stat.S_IREAD)
    try:
        with pytest.raises(PdfSaveError, match="Sem permissão"):
            service.save(session)
        # A sessão continua utilizável após a falha.
        assert len(service.get_annotations(session)) == 1
    finally:
        pdf_path.chmod(stat.S_IREAD | stat.S_IWRITE)
        service.close(session)
