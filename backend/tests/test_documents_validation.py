import pytest

from app.core.errors import BadRequestError, UnsupportedMediaTypeError
from app.services.documents.file_types import (
    clean_original_name,
    sanitize_file_name,
    validate_header,
)
from app.tools import sample_documents as samples


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("../../../../main.py", "main.py"),
        ("..\\..\\windows\\system32\\cmd.exe", "cmd.exe"),
        ("report.pdf", "report.pdf"),
        ("My Report (final).pdf", "My Report (final).pdf"),
        ("rep<ort>|*?.pdf", "rep_ort.pdf"),
        (".hidden.pdf", "hidden.pdf"),
        ("a\x00b\r\n.pdf", "ab.pdf"),
        ("", "document"),
        ("   ", "document"),
    ],
)
def test_sanitize_file_name(raw, expected):
    assert sanitize_file_name(raw) == expected


def test_sanitized_name_never_contains_path_parts_and_is_bounded():
    name = sanitize_file_name("a/b\\c/" + "x" * 500 + ".pdf")
    assert "/" not in name and "\\" not in name and len(name) <= 150 and name.endswith(".pdf")


def test_original_name_keeps_text_but_drops_paths_and_controls():
    assert clean_original_name("C:\\fakepath\\Inspektionsbericht ü.pdf") == "Inspektionsbericht ü.pdf"


@pytest.mark.parametrize("name", ["tool.exe", "run.sh", "installer.apk", "disk.dmg", "x.bat", "macro.xlsm", "page.html"])
def test_dangerous_extensions_rejected(name):
    with pytest.raises(UnsupportedMediaTypeError, match="security"):
        validate_header(name, None, b"%PDF-1.7 whatever")


@pytest.mark.parametrize("name", ["notes.txt", "archive.zip", "noextension", "pic.gif", "old.doc"])
def test_unsupported_extensions_rejected(name):
    with pytest.raises(UnsupportedMediaTypeError):
        validate_header(name, None, b"%PDF-1.7")


def test_executable_content_is_rejected_even_when_renamed():
    for header in (b"MZ\x90\x00 fake exe", b"\x7fELF\x02\x01", b"#!/bin/sh\nrm -rf /"):
        with pytest.raises(UnsupportedMediaTypeError, match="Executable|content"):
            validate_header("report.pdf", "application/pdf", header)


def test_declared_mime_must_match_the_extension():
    with pytest.raises(UnsupportedMediaTypeError, match="does not match"):
        validate_header("a.pdf", "text/html", b"%PDF-1.7")
    # generic types are fine: the content decides
    assert validate_header("a.pdf", "application/octet-stream", b"%PDF-1.7").spec.extension == "pdf"
    assert validate_header("a.pdf", None, b"%PDF-1.7").spec.extension == "pdf"
    assert validate_header("a.pdf", "application/pdf; charset=binary", b"%PDF-1.7").spec.extension == "pdf"


def test_content_must_match_the_extension():
    png = samples.make_png()
    with pytest.raises(UnsupportedMediaTypeError, match="not a valid"):
        validate_header("photo.jpg", "image/jpeg", png)
    with pytest.raises(UnsupportedMediaTypeError, match="not a valid"):
        validate_header("a.xlsx", None, b"just text")
    with pytest.raises(UnsupportedMediaTypeError, match="not a valid"):
        validate_header("a.csv", None, b"\x00\x01\x02\x03binary")


def test_empty_file_is_a_bad_request():
    with pytest.raises(BadRequestError):
        validate_header("a.pdf", "application/pdf", b"")


@pytest.mark.parametrize(
    "name, data",
    [
        ("a.pdf", samples.make_text_pdf()),
        ("a.xlsx", samples.make_xlsx()),
        ("a.xls", samples.make_xls()),
        ("a.docx", samples.make_docx()),
        ("a.png", samples.make_png()),
        ("a.jpg", samples.make_jpeg()),
        ("a.JPEG", samples.make_jpeg()),
        ("a.csv", samples.make_csv()),
    ],
)
def test_every_supported_type_validates(name, data):
    validated = validate_header(name, None, data[:8192])
    assert validated.safe_name.lower().endswith(name.lower().rsplit(".", 1)[1])
