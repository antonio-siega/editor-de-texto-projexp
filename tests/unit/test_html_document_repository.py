from pathlib import Path

import pytest

from domain.interfaces.document_repository import DocumentFormatError, DocumentSaveError
from domain.models.document import Document
from infrastructure.persistence.html_document_repository import HtmlDocumentRepository


def test_save_and_load_keep_accents(tmp_path: Path):
    repository = HtmlDocumentRepository()
    document = Document(html_content="<p><b>Introdução</b> à pesquisa</p>")
    savedPath = repository.save(document, tmp_path / "artigo.html")

    loaded = repository.load(savedPath)
    assert loaded.html_content == document.html_content
    assert loaded.title == "artigo.html"
    assert repository.exists(savedPath)
    assert not [item for item in tmp_path.iterdir() if item.suffix == ".tmp"]


def test_load_missing_file_raises_file_not_found(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        HtmlDocumentRepository().load(tmp_path / "nao_existe.html")


def test_load_non_utf8_raises_format_error(tmp_path: Path):
    path = tmp_path / "latin1.html"
    path.write_bytes("ação".encode("latin-1"))
    with pytest.raises(DocumentFormatError):
        HtmlDocumentRepository().load(path)


def test_save_into_invalid_folder_raises_save_error(tmp_path: Path):
    blockingFile = tmp_path / "arquivo"
    blockingFile.write_text("x")
    with pytest.raises(DocumentSaveError):
        HtmlDocumentRepository().save(Document(), blockingFile / "doc.html")


def test_new_document_title():
    assert Document().title == "Sem título"


def test_plain_text_files_keep_text_format(tmp_path: Path):
    repository = HtmlDocumentRepository()
    notesPath = tmp_path / "notas.md"
    notesPath.write_bytes("﻿# Título\n".encode("utf-8"))  # com BOM, como o Bloco de Notas grava
    document = repository.load(notesPath)
    assert document.is_plain_text
    assert document.html_content == "# Título\n"


def test_binary_file_is_rejected(tmp_path: Path):
    binaryPath = tmp_path / "foto.png"
    binaryPath.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00")
    with pytest.raises(DocumentFormatError):
        HtmlDocumentRepository().load(binaryPath)
