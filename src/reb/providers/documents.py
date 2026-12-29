"""Text, Markdown, PDF (optional `pypdf`), DOCX (stdlib zip) and image OCR
(optional `pytesseract`, languages ara+tur+eng)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from ..domain.errors import RebError
from . import Extraction, FactDraft, limits, textfile


def extract(path: Path, encoding: str | None = None) -> Extraction:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _pdf(path)
    if suffix == ".docx":
        return _docx(path)
    file = textfile.read(path, encoding)
    text = file.text
    lines = text.count("\n") + 1
    return Extraction(
        provider="documents",
        text=text,
        encoding=file.encoding,
        limitations=file.limitations,
        facts=[
            FactDraft(
                fact=f"Text document with {lines} lines and {len(text)} characters.",
                operation="inventory_document",
                normalized={"lines": lines, "characters": len(text)},
                limitations=file.limitations,
            )
        ],
    )


def _pdf(path: Path) -> Extraction:
    try:
        from pypdf import PdfReader
    except ImportError:
        return Extraction(
            provider="documents",
            limitations=["PDF text not extracted: install the 'pdf' extra (pip install reb-agents[pdf])."],
            facts=[FactDraft(fact="PDF document (text not extracted).", operation="inventory_document")],
        )
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        pages.append(f"[page {i}]\n{page.extract_text() or ''}")
    text = "\n\n".join(pages)
    limitations = []
    if len(re.sub(r"\[page \d+\]|\s", "", text)) < 20:
        limitations.append("PDF has little or no text layer; it may be a scan — OCR the page images.")
    return Extraction(
        provider="documents",
        text=text,
        limitations=limitations,
        facts=[
            FactDraft(
                fact=f"PDF document with {len(reader.pages)} pages.",
                operation="inventory_document",
                normalized={"pages": len(reader.pages)},
                limitations=limitations,
            )
        ],
    )


def _docx(path: Path) -> Extraction:
    limits.check_archive(path, "Word document")
    try:
        with zipfile.ZipFile(path) as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
    except (KeyError, ET.ParseError, zipfile.BadZipFile) as exc:
        raise RebError("unreadable_file", f"{path.name} is not a readable Word document: {exc}.") from None
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    breaks = {w + "tab": "\t", w + "br": "\n"}
    lines = [
        "".join((el.text or "") if el.tag == w + "t" else breaks.get(el.tag, "") for run in p.iter(w + "r") for el in run)
        for p in root.iter(w + "p")
    ]
    text = "\n".join(line for line in lines if line.strip())
    return Extraction(
        provider="documents",
        text=text,
        facts=[
            FactDraft(
                fact=f"Word document with {len(lines)} paragraphs.",
                operation="inventory_document",
                normalized={"paragraphs": len(lines)},
            )
        ],
    )


def extract_image(path: Path, language: str | None = None) -> Extraction:
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return Extraction(
            provider="ocr",
            limitations=["Image not OCR'd: install the 'ocr' extra and Tesseract with ara/tur data."],
            facts=[FactDraft(fact="Image (no OCR performed).", operation="inventory_image")],
        )
    lang = language or "ara+tur+eng"
    text = pytesseract.image_to_string(Image.open(path), lang=lang)
    return Extraction(
        provider="ocr",
        text=text,
        limitations=["OCR text may contain recognition errors; check numbers against the image."],
        facts=[
            FactDraft(
                fact=f"Image OCR'd with Tesseract ({lang}): {len(text)} characters recognized.",
                operation="ocr_image",
                normalized={"characters": len(text), "ocr_languages": lang},
                limitations=["OCR text may contain recognition errors."],
            )
        ],
    )
