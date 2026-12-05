"""Document text extraction (PDF via PyMuPDF, DOCX via python-docx) with validation."""
import io
import zipfile

from app.ml.text_utils import normalize_ws


class ExtractionError(Exception):
    """Raised with a user-safe message when a document cannot be read."""


def detect_type(data: bytes, filename: str) -> str:
    """Validate by magic bytes, not just the extension."""
    name = filename.lower()
    if name.endswith(".pdf"):
        if not data.startswith(b"%PDF-"):
            raise ExtractionError("File content is not a valid PDF")
        return "pdf"
    if name.endswith(".docx"):
        if not data.startswith(b"PK"):
            raise ExtractionError("File content is not a valid DOCX")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if "word/document.xml" not in z.namelist():
                    raise ExtractionError("File content is not a valid DOCX")
        except zipfile.BadZipFile as e:
            raise ExtractionError("File content is not a valid DOCX") from e
        return "docx"
    raise ExtractionError("Only PDF and DOCX resumes are supported")


def extract_text(data: bytes, file_type: str) -> str:
    try:
        text = _pdf(data) if file_type == "pdf" else _docx(data)
    except ExtractionError:
        raise
    except Exception as e:  # corrupted / encrypted documents
        raise ExtractionError("The document could not be read. It may be corrupted or password-protected.") from e
    text = normalize_ws(text)
    if len(text) < 80:
        raise ExtractionError(
            "Very little text could be extracted. Scanned/image-only resumes are not supported (no OCR)."
        )
    return text


def _pdf(data: bytes) -> str:
    import pymupdf as fitz  # PyMuPDF

    with fitz.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise ExtractionError("Password-protected PDFs are not supported")
        if doc.page_count > 15:
            raise ExtractionError("Resume is too long (max 15 pages)")
        return "\n".join(page.get_text("text") for page in doc)


def _docx(data: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(data))
    lines = [p.text for p in doc.paragraphs]
    for table in doc.tables:  # many templates put sections in tables
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                if cell._tc not in seen:
                    seen.add(cell._tc)
                    lines.extend(p.text for p in cell.paragraphs)
    return "\n".join(lines)
