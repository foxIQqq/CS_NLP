from __future__ import annotations

import json
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.ollama_client import (
    build_sms_classification_messages,
    call_ollama_chat,
    extract_first_json_object,
)
from app.settings import settings

app = FastAPI(
    title="SMS Spam LLM PoC",
    version="1.0.0",
    description="FastAPI wrapper around Ollama for SMS spam detection proof-of-concept.",
)


class ClassificationRequest(BaseModel):
    """Request body for SMS classification."""

    text: str = Field(..., min_length=1, description="Incoming SMS text.")


class ClassificationResponse(BaseModel):
    """Response body for SMS classification."""

    model: str
    label: str
    confidence: float
    reason: str
    raw_output: str


@app.get("/health")
def healthcheck() -> Dict[str, str]:
    """Return a simple health status for container and FastAPI checks."""
    return {"status": "ok"}


@app.post("/classify", response_model=ClassificationResponse)
def classify_sms(request: ClassificationRequest) -> ClassificationResponse:
    """Classify SMS text as spam or ham using Ollama.

    Args:
        request: Incoming SMS message payload.

    Returns:
        A structured result containing the predicted label and explanation.

    Raises:
        HTTPException: When the model output is not parseable or invalid.
    """
    try:
        ollama_response = call_ollama_chat(
            build_sms_classification_messages(request.text),
            model=settings.ollama_model,
            temperature=0.0,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Ollama request failed: {exc}") from exc

    message = ollama_response.get("message", {})
    raw_output = message.get("content", "")

    parsed: Optional[Dict[str, Any]] = extract_first_json_object(raw_output)
    if parsed is None:
        try:
            parsed = json.loads(raw_output)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=500,
                detail="Model response is not valid JSON. Adjust the prompt or retry.",
            ) from exc

    label = str(parsed.get("label", "")).strip().lower()
    confidence = parsed.get("confidence", 0.0)
    reason = str(parsed.get("reason", "")).strip()

    if label not in {"spam", "ham"}:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected label returned by model: {label!r}",
        )

    try:
        confidence_float = float(confidence)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail="Confidence returned by model is not numeric.",
        ) from exc

    return ClassificationResponse(
        model=settings.ollama_model,
        label=label,
        confidence=max(0.0, min(1.0, confidence_float)),
        reason=reason or "Модель не вернула объяснение.",
        raw_output=raw_output,
    )
