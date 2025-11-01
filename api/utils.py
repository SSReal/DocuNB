from typing import BinaryIO

from fastapi import UploadFile


def extract_text_from_txt(file: BinaryIO) -> str:
    """Read text from a Path or binary file-like object.

    For file-like objects, the function will attempt to seek(0) before reading.
    """
    # file-like
    file.seek(0)
    return file.read().decode()


def extract_text_from_docx(file: BinaryIO) -> str:
    """Extract text from a .docx Path or file-like object."""
    from docx import Document

    file.seek(0)

    parts = []
    doc = Document(file)

    for para in doc.paragraphs:
        parts.append(para.text)
    # also include text from tables (common in docx files)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def extract_text_from_pdf(file: BinaryIO) -> str:
    # Use PyPDF2 for PDF text extraction
    file.seek(0)
    try:
        import PyPDF2
    except Exception as e:
        raise RuntimeError(
            "PyPDF2 is required for PDF extraction. Install with: pip install PyPDF2"
        ) from e

    reader = PyPDF2.PdfReader(file)

    out = []
    for page in reader.pages:
        try:
            ptext = page.extract_text()
        except Exception:
            ptext = ""
        out.append(ptext or "")
    return "\n".join(out)


def extract_text_from_link(url: str) -> str:
    """Extract text content from a web page given its URL."""
    import requests
    from bs4 import BeautifulSoup

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6 Safari/605.1.15",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        text = soup.get_text(separator="\n", strip=True)
        return text
    except requests.RequestException as e:
        raise RuntimeError(f"Failed to fetch URL {url}: {e}") from e


def get_file_content(file: UploadFile) -> str:
    """Extract text content from an uploaded file based on its content type."""
    content_type: str = file.content_type or ""
    if content_type.startswith("text/"):
        return extract_text_from_txt(file.file)
    elif content_type in [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ]:
        return extract_text_from_docx(file.file)
    elif content_type == "application/pdf":
        return extract_text_from_pdf(file.file)
    else:
        raise ValueError(f"Unsupported file type: {content_type}")
