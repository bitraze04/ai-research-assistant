"""Identify uploaded files by their contents and extract their text."""

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import BinaryIO

import docx
from docx.table import Table
from pypdf import PdfReader

from app.domain.exceptions.documents import DocumentParseError

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TEXT = "text/plain"
MARKDOWN = "text/markdown"
EXTENSIONS = {".pdf": PDF, ".docx": DOCX, ".txt": TEXT, ".md": MARKDOWN, ".markdown": MARKDOWN}

# A DOCX is a zip archive: refuse ones that would expand to something huge.
MAX_DOCX_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_DOCX_ENTRIES = 5000


@dataclass(frozen=True)
class Block:
    """A paragraph-sized piece of text and where it came from."""

    text: str
    page: int | None = None
    heading: str | None = None


@dataclass(frozen=True)
class ParsedDocument:
    blocks: list[Block]
    page_count: int | None = None


def detect_content_type(file: BinaryIO, filename: str) -> str:
    """The file's real type, from its contents. The extension must agree; the
    type claimed by the browser is ignored."""
    expected = EXTENSIONS.get(PurePath(filename).suffix.lower())
    if expected is None:
        raise DocumentParseError("Unsupported file type. Upload a PDF, DOCX, TXT or Markdown file.")
    file.seek(0)
    head = file.read(1024)
    if b"%PDF-" in head:
        actual = PDF
    elif head.startswith(b"PK\x03\x04"):
        file.seek(0)
        _check_docx_archive(file)
        actual = DOCX
    elif expected in (TEXT, MARKDOWN) and (b"\x00" not in head or head[:2] in (b"\xff\xfe", b"\xfe\xff")):
        actual = expected
    else:
        actual = None
    file.seek(0)
    if actual != expected:
        raise DocumentParseError("The file's contents don't match its extension.")
    return actual


def _check_docx_archive(file: BinaryIO) -> None:
    try:
        with zipfile.ZipFile(file) as archive:
            entries = archive.infolist()
    except zipfile.BadZipFile:
        raise DocumentParseError("The file is damaged and can't be opened.") from None
    if not any(e.filename == "word/document.xml" for e in entries):
        raise DocumentParseError("The file's contents don't match its extension.")
    # zipfile never reads past an entry's declared size, so these are reliable.
    if len(entries) > MAX_DOCX_ENTRIES or sum(e.file_size for e in entries) > MAX_DOCX_UNCOMPRESSED_BYTES:
        raise DocumentParseError("The document is too large once unpacked.")


def parse_document(path: Path, content_type: str, *, max_pages: int) -> ParsedDocument:
    """Extract text. Raises DocumentParseError with a message for the user."""
    try:
        if content_type == PDF:
            parsed = _parse_pdf(path, max_pages)
        elif content_type == DOCX:
            parsed = _parse_docx(path)
        else:
            parsed = _parse_text(path, markdown=content_type == MARKDOWN)
    except DocumentParseError:
        raise
    except Exception as exc:  # parsers raise many types on damaged files
        raise DocumentParseError("The file is damaged or uses features that aren't supported.") from exc
    if not parsed.blocks:
        if content_type == PDF:
            raise DocumentParseError("No text was found. Scanned PDFs (images of pages) aren't supported yet.")
        raise DocumentParseError("The document contains no text.")
    return parsed


_LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "­": "", " ": " "})
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _clean(text: str) -> str:
    # PostgreSQL can't store NUL, and lone surrogates can't be encoded.
    text = text.encode("utf-8", "ignore").decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL.sub("", text).translate(_LIGATURES)
    return re.sub(r"[ \t]+", " ", text).strip()


def _paragraphs(text: str) -> list[str]:
    return [p for p in (_clean(part) for part in re.split(r"\n\s*\n", text)) if p]


def _parse_pdf(path: Path, max_pages: int) -> ParsedDocument:
    with path.open("rb") as file:
        reader = PdfReader(file)
        if reader.is_encrypted and not reader.decrypt(""):
            raise DocumentParseError("The PDF is password-protected. Remove the password and upload it again.")
        page_count = len(reader.pages)
        if page_count > max_pages:
            raise DocumentParseError(f"The PDF has {page_count} pages; the limit is {max_pages}.")
        blocks: list[Block] = []
        for number, page in enumerate(reader.pages, start=1):
            # Rejoin words hyphenated across lines ("retrie-\nval").
            text = re.sub(r"([a-z])-\n([a-z])", r"\1\2", page.extract_text() or "")
            blocks.extend(Block(p, page=number) for p in _paragraphs(text))
    return ParsedDocument(blocks, page_count)


def _parse_docx(path: Path) -> ParsedDocument:
    blocks: list[Block] = []
    heading: str | None = None
    for item in docx.Document(str(path)).iter_inner_content():
        if isinstance(item, Table):
            rows = []
            for row in item.rows:
                cells = {id(cell._tc): _clean(cell.text) for cell in row.cells}  # merged cells repeat
                rows.append(" | ".join(text for text in cells.values() if text))
            text = "\n".join(row for row in rows if row)
        else:
            text = _clean(item.text)
            style = (item.style.name if item.style is not None else "") or ""
            if text and (style.startswith("Heading") or style == "Title"):
                heading = text[:300]
        if text:
            blocks.append(Block(text, heading=heading))
    return ParsedDocument(blocks)


def _decode(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")  # older Windows files


def _parse_text(path: Path, *, markdown: bool) -> ParsedDocument:
    text = _decode(path.read_bytes()).replace("\r\n", "\n").replace("\r", "\n")
    if not markdown:
        return ParsedDocument([Block(p) for p in _paragraphs(text)])

    blocks: list[Block] = []
    heading: str | None = None
    buffer: list[str] = []
    in_code = False

    def flush() -> None:
        blocks.extend(Block(p, heading=heading) for p in _paragraphs("\n".join(buffer)))
        buffer.clear()

    for line in text.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
        match = None if in_code else re.match(r"^#{1,6}\s+(.+?)\s*#*$", line)
        if match:
            flush()
            heading = _clean(match.group(1))[:300] or heading
        buffer.append(line)
    flush()
    return ParsedDocument(blocks)
