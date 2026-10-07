"""Image metadata and OCR text (no visual defect detection - that is a later phase)."""

import logging
import warnings
from pathlib import Path

from app.models.enums import FileType
from app.services.documents.extraction import (
    METHOD_IMAGE_NO_OCR,
    METHOD_IMAGE_OCR,
    ExtractionResult,
    TextBudget,
    clean_text,
)
from app.services.documents.processors.base import CorruptDocumentError, DocumentProcessor
from app.services.documents.processors.ocr import OCRProcessor, get_ocr_processor
from app.core.config import settings

logger = logging.getLogger("app.documents.image")

MAX_IMAGE_PIXELS = 100_000_000  # decompression-bomb guard (a 10k x 10k image)
_OCR_MAX_SIDE = 3000


class ImageProcessor(DocumentProcessor):
    file_types = (FileType.IMAGE,)

    def __init__(self, ocr: OCRProcessor | None = None):
        self._ocr = ocr

    @property
    def ocr(self) -> OCRProcessor:
        return self._ocr or get_ocr_processor()

    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        import numpy as np
        from PIL import Image, ImageOps

        Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(path) as image:
                    image.load()
                    fmt, mode = image.format, image.mode
                    dpi = image.info.get("dpi")
                    prepared = ImageOps.exif_transpose(image)  # honour the camera's rotation
                    width, height = prepared.size
                    if prepared.mode in ("RGBA", "LA", "P"):
                        rgba = prepared.convert("RGBA")
                        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                        prepared = Image.alpha_composite(background, rgba)
                    rgb = prepared.convert("RGB")
                    if max(rgb.size) > _OCR_MAX_SIDE:
                        rgb.thumbnail((_OCR_MAX_SIDE, _OCR_MAX_SIDE))
                    pixels = np.asarray(rgb, dtype=np.uint8)
        except Exception as exc:
            raise CorruptDocumentError("The image could not be read. It may be damaged or too large.") from exc

        metadata = {
            "width": width,
            "height": height,
            "format": fmt,
            "mode": mode,
            "dpi": [round(float(v)) for v in dpi] if dpi else None,
            "ocr_used": False,
        }
        notes: list[str] = []

        if not self.ocr.enabled:
            notes.append("OCR is disabled on this server, so no text was extracted from the image.")
            return ExtractionResult(
                method=METHOD_IMAGE_NO_OCR,
                metadata=metadata,
                warnings=notes,
                pages=[{"page_number": 1, "text": "", "ocr_used": False, "ocr_confidence": None, "lines": []}],
                page_count=1,
            )

        ocr_page = self.ocr.recognize(pixels)
        budget = TextBudget(settings.EXTRACT_MAX_TEXT_CHARS)
        text = budget.take(clean_text(ocr_page.text))
        if not text.strip():
            notes.append("No text was detected in the image.")
        if budget.truncated:
            notes.append("The extracted text was truncated.")
        metadata.update({"ocr_used": True, "line_count": len(ocr_page.lines)})
        return ExtractionResult(
            method=METHOD_IMAGE_OCR,
            full_text=text,
            pages=[
                {
                    "page_number": 1,
                    "text": text,
                    "ocr_used": True,
                    "ocr_confidence": ocr_page.confidence,
                    "lines": ocr_page.to_dict_lines(),
                }
            ],
            page_count=1,
            ocr_used=True,
            ocr_confidence=ocr_page.confidence,
            metadata=metadata,
            warnings=notes,
        )
