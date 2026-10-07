"""OCR with PaddleOCR.

`OCRProcessor` is the only code that knows about PaddleOCR. Processors hand it an
image (a numpy RGB array) and get back plain text lines with confidences, so the rest
of the pipeline - and the tests - can run with a fake engine, and another OCR engine
could be swapped in without touching the PDF or image processors.

PaddleOCR is imported lazily: the API starts (and non-OCR documents process) even when
it is not installed, and the models are loaded on first use, once, behind a lock.
"""

import logging
import os
import threading
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.core.config import settings
from app.services.documents.processors.base import OCRUnavailableError

logger = logging.getLogger("app.documents.ocr")


@dataclass(frozen=True)
class OCRLine:
    text: str
    confidence: float | None
    box: tuple[int, int, int, int] | None = None  # x_min, y_min, x_max, y_max in image pixels


@dataclass
class OCRPage:
    lines: list[OCRLine] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)

    @property
    def confidence(self) -> float | None:
        scores = [line.confidence for line in self.lines if line.confidence is not None]
        return round(sum(scores) / len(scores), 4) if scores else None

    def to_dict_lines(self) -> list[dict[str, Any]]:
        return [
            {"text": line.text, "confidence": line.confidence, "box": list(line.box) if line.box else None}
            for line in self.lines
        ]


class OCREngine(Protocol):
    def recognize(self, image: Any) -> OCRPage:
        """`image`: numpy uint8 array, shape (height, width, 3), RGB."""


class PaddleOCREngine:
    """PaddleOCR 3.x (PP-OCRv5 mobile models by default; downloaded and cached on first use)."""

    def __init__(self) -> None:
        # Skip PaddleX's slow "which model hoster is reachable" probe on every start.
        os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
        try:
            from paddleocr import PaddleOCR
        except ImportError as exc:  # paddlepaddle / paddleocr not installed (e.g. Python 3.14)
            raise OCRUnavailableError() from exc
        logger.info("Loading PaddleOCR models (first use can take a while)")
        self._ocr = PaddleOCR(
            text_detection_model_name=settings.OCR_DET_MODEL,
            text_recognition_model_name=settings.OCR_REC_MODEL,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            enable_mkldnn=False,  # oneDNN paths are unreliable on some CPUs / Paddle builds
        )
        self._lock = threading.Lock()  # the Paddle predictor is not safe for concurrent calls

    def recognize(self, image: Any) -> OCRPage:
        # PaddleOCR expects BGR ndarrays (OpenCV convention).
        bgr = image[:, :, ::-1].copy()
        with self._lock:
            results = self._ocr.predict(bgr)
        page = OCRPage()
        for result in results:
            texts = result.get("rec_texts") or []
            scores = result.get("rec_scores") or []
            boxes = result.get("rec_boxes")
            for index, text in enumerate(texts):
                text = str(text).strip()
                if not text:
                    continue
                score = float(scores[index]) if index < len(scores) else None
                box = None
                if boxes is not None and index < len(boxes):
                    x1, y1, x2, y2 = (int(v) for v in boxes[index][:4])
                    box = (x1, y1, x2, y2)
                page.lines.append(OCRLine(text=text, confidence=None if score is None else round(score, 4), box=box))
        return page


class OCRProcessor:
    """Facade used by the PDF and image processors."""

    def __init__(self, engine_factory=PaddleOCREngine):
        self._engine_factory = engine_factory
        self._engine: OCREngine | None = None
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        return settings.OCR_ENABLED

    def _get_engine(self) -> OCREngine:
        if self._engine is None:
            with self._lock:
                if self._engine is None:
                    try:
                        self._engine = self._engine_factory()
                    except OCRUnavailableError:
                        raise
                    except Exception as exc:  # model download / load failure
                        logger.exception("Could not initialise the OCR engine")
                        raise OCRUnavailableError() from exc
        return self._engine

    def warm_up(self) -> None:
        try:
            self._get_engine()
            logger.info("OCR engine ready")
        except OCRUnavailableError:
            logger.warning("OCR engine could not be loaded; scanned documents will fail until it can")

    def recognize(self, image: Any) -> OCRPage:
        engine = self._get_engine()
        try:
            return engine.recognize(image)
        except OCRUnavailableError:
            raise
        except Exception as exc:
            logger.exception("OCR failed")
            raise OCRUnavailableError("Text recognition (OCR) failed for this document.") from exc


_processor: OCRProcessor | None = None
_processor_lock = threading.Lock()


def get_ocr_processor() -> OCRProcessor:
    global _processor
    if _processor is None:
        with _processor_lock:
            if _processor is None:
                _processor = OCRProcessor()
    return _processor


def set_ocr_processor(processor: OCRProcessor | None) -> None:
    """Swap the process-wide OCR processor (tests inject a fake engine; None resets)."""
    global _processor
    _processor = processor
