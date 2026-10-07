from typing import Literal

from app.schemas.base import CamelModel


class HealthOut(CamelModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    database: Literal["connected", "disconnected"]
    # Phase 3: document pipeline readiness. Optional so older clients ignore them.
    storage: Literal["ready", "unavailable"] = "ready"
    ocr: Literal["available", "disabled", "unavailable"] = "available"
