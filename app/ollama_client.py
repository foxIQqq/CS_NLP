from __future__ import annotations

from typing import Any, Dict, List, Optional

import requests

from app.settings import settings


def build_sms_classification_messages(text: str) -> List[Dict[str, str]]:
    """Build a chat message list for SMS spam classification.

    Args:
        text: SMS message text that needs to be classified.

    Returns:
        A list of chat messages compatible with Ollama's /api/chat endpoint.
    """
    system_prompt = (
        "You are a strict SMS spam classifier for a telecom provider. "
        "Classify the message as either spam or ham. "
        "Return ONLY valid JSON with keys: label, confidence, reason. "
        "label must be exactly 'spam' or 'ham'. "
        "confidence must be a number between 0 and 1. "
        "reason must be a short Russian explanation."
    )
    user_prompt = (
        "Analyze the following SMS message and classify it.\n\n"
        f"SMS:\n{text}\n\n"
        "Remember: respond with JSON only."
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def call_ollama_chat(
    messages: List[Dict[str, str]],
    *,
    model: Optional[str] = None,
    temperature: float = 0.0,
) -> Dict[str, Any]:
    """Call Ollama's chat endpoint and return the parsed JSON response.

    Args:
        messages: Chat messages for the model.
        model: Model name to use. Defaults to the configured model.
        temperature: Sampling temperature.

    Returns:
        Parsed JSON payload returned by Ollama.

    Raises:
        requests.RequestException: If the HTTP request fails.
        ValueError: If the response cannot be parsed as JSON.
    """
    payload = {
        "model": model or settings.ollama_model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature},
    }
    response = requests.post(
        f"{settings.ollama_base_url}/api/chat",
        json=payload,
        timeout=settings.request_timeout_seconds,
    )
    response.raise_for_status()
    return response.json()


def extract_first_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Extract the first JSON object from a text blob.

    Args:
        text: Raw model output.

    Returns:
        The first decoded JSON object, or None if parsing fails.
    """
    import json
    import re

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
