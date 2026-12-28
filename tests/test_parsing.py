# BytesIO saves a DOCX into memory
from io import BytesIO

# pymupdf and Document create sample files for the tests
import pymupdf

# pytest runs the tests
import pytest
from docx import Document

# the code we are testing
from app.parsing import MAX_BYTES, ParseError, parse_resume


# makes a one-page PDF in memory
def make_pdf(text):
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), text)
    return pdf.tobytes()


# makes a DOCX with a paragraph and a table
def make_docx():
    document = Document()
    document.add_paragraph("Asha")
    document.add_table(rows=1, cols=1).cell(0, 0).text = "Python"
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# each supported type gives back its text
@pytest.mark.parametrize(
    "name, data",
    [("a.txt", b"Python"), ("a.pdf", make_pdf("Python")), ("a.docx", make_docx())],
)
def test_valid_files(name, data):
    assert "Python" in parse_resume(name, data).text


# bad files are rejected with our own error
@pytest.mark.parametrize(
    "name, data",
    [
        ("a.exe", b"hello"),
        ("a.txt", b""),
        ("a.txt", b"   "),
        ("a.pdf", b"not a pdf"),
        ("a.docx", b"not a docx"),
        ("a.txt", b"x" * (MAX_BYTES + 1)),
    ],
)
def test_bad_files(name, data):
    with pytest.raises(ParseError):
        parse_resume(name, data)


# the same content gives the same fingerprint, whatever the name
def test_same_content_same_hash():
    first = parse_resume("a.txt", b"Python")
    second = parse_resume("b.txt", b"Python")
    assert first.file_hash == second.file_hash
