"""Real text extraction for PDF (PyMuPDF + OCR fallback) and DOCX (python-docx)."""

from __future__ import annotations

import io
import shutil
from dataclasses import dataclass
from typing import Literal

import pymupdf
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from PIL import Image

ExtractionMethod = Literal["pymupdf", "pymupdf_ocr", "python_docx", "none"]


class ResumeExtractionError(Exception):
    """Structured user-facing extraction error."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class ExtractionResult:
    text: str
    method: ExtractionMethod
    page_count: int
    word_count: int
    is_scanned: bool
    ocr_available: bool
    ocr_used: bool
    warnings: list[str]
    layout_metrics: dict[str, int | float | bool]


def is_tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def _clean_extracted_text(raw: str) -> str:
    lines = [line.rstrip() for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    # Collapse runs of 3+ blank lines to at most 1 blank line
    cleaned: list[str] = []
    blank_run = 0
    for line in lines:
        if not line.strip():
            blank_run += 1
            if blank_run <= 1:
                cleaned.append("")
        else:
            blank_run = 0
            cleaned.append(line.strip())
    return "\n".join(cleaned).strip()


def _extract_pdf(file_bytes: bytes) -> ExtractionResult:
    warnings: list[str] = []
    ocr_available = is_tesseract_available()

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ResumeExtractionError(
            "corrupted_pdf",
            "The uploaded PDF file appears to be corrupted or unreadable.",
        ) from exc

    try:
        if doc.is_encrypted or doc.needs_pass:
            raise ResumeExtractionError(
                "password_protected_pdf",
                "This PDF is password-protected. Please upload an unlocked copy.",
            )

        page_count = len(doc)
        if page_count == 0:
            raise ResumeExtractionError(
                "empty_pdf",
                "The uploaded PDF contains no pages.",
            )

        page_texts: list[str] = []
        image_count = 0
        for page in doc:
            # Sort blocks vertically/horizontally for better multi-column reading order
            page_texts.append(page.get_text("text", sort=True) or "")
            image_count += len(page.get_images(full=True))

        text = _clean_extracted_text("\n\n".join(page_texts))
        words = text.split()
        word_count = len(words)
        avg_words_per_page = word_count / max(page_count, 1)

        # Heuristic: very sparse text + embedded images (or near-zero text across pages) indicates a scanned PDF
        is_scanned = (avg_words_per_page < 25 and image_count > 0) or (word_count == 0 and image_count > 0)
        ocr_used = False
        method: ExtractionMethod = "pymupdf"

        if is_scanned:
            if ocr_available:
                import pytesseract

                ocr_pages: list[str] = []
                for page in doc:
                    pix = page.get_pixmap(dpi=220)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_pages.append(pytesseract.image_to_string(img) or "")
                ocr_text = _clean_extracted_text("\n\n".join(ocr_pages))
                if len(ocr_text.split()) > word_count:
                    text = ocr_text
                    words = text.split()
                    word_count = len(words)
                    ocr_used = True
                    method = "pymupdf_ocr"
                    warnings.append(
                        "Scanned PDF detected; text was extracted using Tesseract OCR fallback."
                    )
            else:
                warnings.append(
                    "Scanned/image-based PDF detected, but Tesseract OCR is not installed on this server."
                )

        if word_count == 0:
            if is_scanned and not ocr_available:
                raise ResumeExtractionError(
                    "scanned_pdf_no_ocr",
                    "This PDF appears to be a scanned image with no selectable text, and Tesseract OCR is unavailable on the server. Please upload a text-based PDF or DOCX.",
                )
            raise ResumeExtractionError(
                "empty_pdf",
                "No readable text could be extracted from this PDF.",
            )

        bullet_count = sum(1 for ln in text.splitlines() if ln.lstrip().startswith(("•", "-", "*", "▪", "◦")))
        return ExtractionResult(
            text=text,
            method=method,
            page_count=page_count,
            word_count=word_count,
            is_scanned=is_scanned,
            ocr_available=ocr_available,
            ocr_used=ocr_used,
            warnings=warnings,
            layout_metrics={
                "page_count": page_count,
                "word_count": word_count,
                "image_count": image_count,
                "bullet_lines": bullet_count,
                "avg_words_per_page": round(word_count / max(page_count, 1), 1),
                "has_multi_page": page_count > 1,
            },
        )
    finally:
        doc.close()


def _extract_docx(file_bytes: bytes) -> ExtractionResult:
    try:
        doc = Document(io.BytesIO(file_bytes))
    except (PackageNotFoundError, ValueError, KeyError) as exc:
        raise ResumeExtractionError(
            "corrupted_docx",
            "The uploaded DOCX file appears to be corrupted or invalid.",
        ) from exc
    except Exception as exc:
        raise ResumeExtractionError(
            "corrupted_docx",
            "Unable to open the uploaded DOCX document.",
        ) from exc

    blocks: list[str] = []
    for para in doc.paragraphs:
        if para.text.strip():
            blocks.append(para.text.strip())

    # Include table cells so two-column or grid-formatted resumes aren't missed
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip().replace("\n", " | ") for cell in row.cells if cell.text.strip()]
            if row_cells:
                # Deduplicate adjacent merged cell repeats
                deduped: list[str] = []
                for val in row_cells:
                    if not deduped or deduped[-1] != val:
                        deduped.append(val)
                blocks.append(" | ".join(deduped))

    text = _clean_extracted_text("\n".join(blocks))
    words = text.split()
    word_count = len(words)
    if word_count == 0:
        raise ResumeExtractionError(
            "empty_docx",
            "The uploaded DOCX file contains no readable text.",
        )

    estimated_pages = max(1, round(word_count / 450))
    bullet_count = sum(1 for ln in text.splitlines() if ln.lstrip().startswith(("•", "-", "*", "▪", "◦")))

    return ExtractionResult(
        text=text,
        method="python_docx",
        page_count=estimated_pages,
        word_count=word_count,
        is_scanned=False,
        ocr_available=is_tesseract_available(),
        ocr_used=False,
        warnings=[],
        layout_metrics={
            "page_count": estimated_pages,
            "word_count": word_count,
            "table_count": len(doc.tables),
            "bullet_lines": bullet_count,
            "avg_words_per_page": round(word_count / max(estimated_pages, 1), 1),
            "has_multi_page": estimated_pages > 1,
        },
    )


def extract_resume_text(file_bytes: bytes, extension: str) -> ExtractionResult:
    if not file_bytes:
        raise ResumeExtractionError("empty_file", "The uploaded file is empty.")

    ext = extension.lower().lstrip(".")
    if ext == "pdf":
        return _extract_pdf(file_bytes)
    if ext == "docx":
        return _extract_docx(file_bytes)

    raise ResumeExtractionError(
        "unsupported_type",
        "Unsupported file format. Please upload a PDF or DOCX file.",
    )
