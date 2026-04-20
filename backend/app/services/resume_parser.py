from io import BytesIO
from pathlib import Path

from docx import Document
from PyPDF2 import PdfReader

from ..utils.text_utils import normalize_text


def extract_text_from_upload(file_storage):
    filename = (file_storage.filename or "").lower()
    data = file_storage.read()
    if filename.endswith(".pdf"):
        return extract_pdf_text(data)
    if filename.endswith(".docx"):
        return extract_docx_text(data)
    if filename.endswith(".txt"):
        return normalize_text(data.decode("utf-8", errors="ignore"))
    raise ValueError("Unsupported file type. Please upload PDF, DOCX, or TXT.")


def extract_pdf_text(raw_bytes):
    reader = PdfReader(BytesIO(raw_bytes))
    content = []
    for page in reader.pages:
        content.append(page.extract_text() or "")
    return normalize_text(" ".join(content))


def extract_docx_text(raw_bytes):
    document = Document(BytesIO(raw_bytes))
    content = [paragraph.text for paragraph in document.paragraphs]
    return normalize_text(" ".join(content))


def extract_text_from_path(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf_text(path.read_bytes())
    if suffix == ".docx":
        return extract_docx_text(path.read_bytes())
    return normalize_text(path.read_text(encoding="utf-8"))