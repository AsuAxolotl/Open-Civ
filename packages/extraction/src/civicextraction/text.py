"""Text and PDF extraction with an explicit OCR fallback boundary."""

import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader


def extract_text(path: Path) -> str:
    """Extract text from plain text, HTML, or text-based PDF files."""
    suffix = path.suffix.lower()
    if suffix in {".txt", ".html", ".htm"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    raise ValueError(f"Unsupported document type: {suffix}")


def ocr_pdf(path: Path, output_path: Path) -> Path:
    """Run OCRmyPDF (which invokes Tesseract) without overwriting the input archive."""
    if shutil.which("ocrmypdf") is None:
        raise RuntimeError("OCRmyPDF is not installed; install it with Tesseract to enable OCR.")
    subprocess.run(
        ["ocrmypdf", "--skip-text", "--output-type", "pdf", str(path), str(output_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return output_path
