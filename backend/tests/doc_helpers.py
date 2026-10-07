"""Shared helpers for the document tests."""

import io

from app.services.documents.processors import OCRProcessor, set_ocr_processor
from app.services.documents.processors.ocr import OCRLine, OCRPage
from tests.factories import auth


class FakeOCREngine:
    """Deterministic stand-in for PaddleOCR so most tests do not need the real models."""

    def __init__(self, text: str = "SCANNED TEXT 123", confidence: float = 0.93, fail: bool = False):
        self.text = text
        self.confidence = confidence
        self.fail = fail
        self.calls = 0

    def recognize(self, image):
        self.calls += 1
        if self.fail:
            raise RuntimeError("engine exploded /secret/path.py line 12")
        return OCRPage(lines=[OCRLine(self.text, self.confidence, (1, 2, 30, 40))])


def install_fake_ocr(**kwargs) -> FakeOCREngine:
    engine = FakeOCREngine(**kwargs)
    set_ocr_processor(OCRProcessor(engine_factory=lambda: engine))
    return engine


def upload(client, user, name, data: bytes, *, mime: str | None = None, **fields):
    """POST /api/documents/upload as `user`. `fields` are the optional form fields."""
    files = {"file": (name, io.BytesIO(data), mime) if mime is not None else (name, io.BytesIO(data))}
    form = {k: str(v) for k, v in fields.items() if v is not None}
    return client.post("/api/documents/upload", files=files, data=form, headers=auth(user))


def get(client, user, path):
    return client.get(f"/api/documents{path}", headers=auth(user))


def upload_ok(client, user, name, data, **kwargs) -> dict:
    response = upload(client, user, name, data, **kwargs)
    assert response.status_code == 201, response.text
    return response.json()
