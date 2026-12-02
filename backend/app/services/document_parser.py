"""
Document parsing service: PDF, DOCX, XLSX, TXT.
"""
from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import TypedDict

from app.core.logging import get_logger

logger = get_logger(__name__)


class ParsedDocument(TypedDict):
    text: str
    page_count: int
    anchors: list[dict]  # List of SourceAnchor-ready dicts


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_txt(data: bytes) -> ParsedDocument:
    text = data.decode("utf-8", errors="replace")
    lines = text.splitlines()
    anchors = []
    for i, line in enumerate(lines):
        if line.strip():
            anchors.append({
                "page_number": 1,
                "paragraph_index": i,
                "excerpt": line.strip()[:500],
            })
    return {
        "text": text,
        "page_count": 1,
        "anchors": anchors,
    }


def parse_pdf(data: bytes) -> ParsedDocument:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        logger.warning("PyMuPDF not installed, skipping PDF parse")
        return {"text": "", "page_count": 0, "anchors": []}

    doc = fitz.open(stream=data, filetype="pdf")
    full_text_parts = []
    anchors = []
    for page_num, page in enumerate(doc, start=1):
        page_text = page.get_text("text")
        full_text_parts.append(page_text)
        # Extract paragraphs as anchors
        blocks = page.get_text("blocks")
        for bi, block in enumerate(blocks):
            # block: (x0, y0, x1, y1, text, block_no, block_type)
            if len(block) >= 5 and block[4].strip():
                anchors.append({
                    "page_number": page_num,
                    "paragraph_index": bi,
                    "excerpt": block[4].strip()[:500],
                    "bbox": {
                        "x0": block[0], "y0": block[1],
                        "x1": block[2], "y1": block[3],
                    },
                })
    doc.close()
    return {
        "text": "\n".join(full_text_parts),
        "page_count": len(doc),
        "anchors": anchors,
    }


def parse_docx(data: bytes) -> ParsedDocument:
    try:
        import docx
    except ImportError:
        logger.warning("python-docx not installed, skipping DOCX parse")
        return {"text": "", "page_count": 1, "anchors": []}

    doc = docx.Document(io.BytesIO(data))
    paragraphs = []
    anchors = []
    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if text:
            paragraphs.append(text)
            anchors.append({
                "page_number": None,
                "section_label": para.style.name if para.style else None,
                "paragraph_index": i,
                "excerpt": text[:500],
            })
    return {
        "text": "\n".join(paragraphs),
        "page_count": 1,
        "anchors": anchors,
    }


def parse_xlsx(data: bytes) -> ParsedDocument:
    try:
        import openpyxl
    except ImportError:
        logger.warning("openpyxl not installed, skipping XLSX parse")
        return {"text": "", "page_count": 1, "anchors": []}

    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    text_parts = []
    anchors = []
    for sheet_idx, sheet in enumerate(wb.worksheets):
        for ri, row in enumerate(sheet.iter_rows(values_only=True)):
            row_text = " | ".join(str(c) for c in row if c is not None)
            if row_text.strip():
                text_parts.append(row_text)
                anchors.append({
                    "page_number": sheet_idx + 1,
                    "section_label": sheet.title,
                    "table_index": sheet_idx,
                    "row_index": ri,
                    "excerpt": row_text[:500],
                })
    return {
        "text": "\n".join(text_parts),
        "page_count": len(wb.worksheets),
        "anchors": anchors,
    }


def parse_document(data: bytes, file_extension: str) -> ParsedDocument:
    ext = file_extension.lower().lstrip(".")
    parser_map = {
        "txt": parse_txt,
        "pdf": parse_pdf,
        "docx": parse_docx,
        "doc": parse_docx,
        "xlsx": parse_xlsx,
        "xls": parse_xlsx,
    }
    parser = parser_map.get(ext)
    if parser is None:
        logger.warning("No parser for extension", ext=ext)
        return {"text": "", "page_count": 0, "anchors": []}
    return parser(data)
