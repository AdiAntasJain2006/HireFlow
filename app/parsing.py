# hashlib creates a fingerprint of the file, to spot duplicates
import hashlib

# BytesIO lets bytes in memory behave like a file
from io import BytesIO

# Path helps us read the file extension
from pathlib import Path

# pymupdf reads PDF files
import pymupdf

# Document opens DOCX files (package name: python-docx)
from docx import Document

# Table lets us recognise a table inside a DOCX
from docx.table import Table

# the shape of our result
from app.schemas import ParsedResume

# our own limit of 5 MB
MAX_BYTES = 5 * 1024 * 1024


# raised when a resume cannot be used
class ParseError(Exception):
    pass


# reads the text of every PDF page
def read_pdf(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise ParseError("The PDF is password protected")
        return "\n".join(page.get_text() for page in pdf)


# reads paragraphs and tables, in the order they appear
def read_docx(data: bytes) -> str:
    lines = []
    for block in Document(BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                lines.append(" | ".join(cell.text for cell in row.cells))
        else:
            lines.append(block.text)
    return "\n".join(lines)


# reads a plain text file
def read_txt(data: bytes) -> str:
    return data.decode("utf-8-sig")


# which function reads which file type
READERS = {".pdf": read_pdf, ".docx": read_docx, ".txt": read_txt}


# checks the file, then returns its text and fingerprint
def parse_resume(filename: str, data: bytes) -> ParsedResume:
    reader = READERS.get(Path(filename).suffix.lower())

    if reader is None:
        raise ParseError("Only PDF, DOCX and TXT files are allowed")
    if not data:
        raise ParseError("The file is empty")
    if len(data) > MAX_BYTES:
        raise ParseError("The file is larger than 5 MB")

    try:
        text = reader(data).strip()
    except ParseError:
        raise
    except Exception as error:
        # the libraries raise many error types for damaged files
        raise ParseError("The file is damaged or cannot be read") from error

    if not text:
        raise ParseError("No text found. A scanned resume needs OCR")
    # OCR is used where we need to read the text from an image, but we don't do that here

    return ParsedResume(
        filename=filename,
        file_hash=hashlib.sha256(data).hexdigest(),
        text=text,
    )
    # hashing -: file → SHA-256 → file_hash → UNIQUE (run_id, file_hash)
