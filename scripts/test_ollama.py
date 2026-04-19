"""Terminal script for testing the Ollama server directly from the host machine."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List
from urllib import error, request


SAMPLE_MESSAGES: List[str] = [
    "URGENT! You have won a free iPhone. Click the link to claim now.",
    "Your bank account has been restricted. Verify your details immediately.",
    "Claim your refund now by replying YES to this message.",
    "Hi, are we still meeting at 18:30 today?",
    "Delivery update: your parcel will arrive tomorrow between 12 and 14.",
    "Your subscription was renewed successfully; no action is required.",
]


def build_payload(text: str, model: str) -> Dict[str, Any]:
    """Build a chat request payload for Ollama.

    Args:
        text: SMS text to test.
        model: Ollama model name.

    Returns:
        Dictionary compatible with Ollama's /api/chat endpoint.
    """
    system_prompt = (
        "You are a strict SMS spam classifier. Return JSON only with "
        "keys label, confidence, reason."
    )
    user_prompt = f"SMS:\n{text}\n"
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.0},
    }


def extract_answer(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Extract a structured answer from Ollama's chat response.

    Args:
        payload: JSON response returned by Ollama.

    Returns:
        Parsed inner JSON object if it exists, otherwise a fallback dictionary.
    """
    message = payload.get("message", {}) if isinstance(payload, dict) else {}
    content = message.get("content", "") if isinstance(message, dict) else ""
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {"raw_output": content}


def call_ollama(base_url: str, model: str, text: str) -> Dict[str, Any]:
    """Send one SMS message to Ollama and return the parsed JSON response.

    Args:
        base_url: Base URL of the Ollama server.
        model: Ollama model name.
        text: SMS text to classify.

    Returns:
        Decoded JSON response from Ollama.
    """
    payload = build_payload(text=text, model=model)
    req = request.Request(
        f"{base_url}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    """Run several direct Ollama checks and print structured answers."""
    parser = argparse.ArgumentParser(description="Test direct access to Ollama.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:11434",
        help="Base URL of the Ollama server.",
    )
    parser.add_argument(
        "--model",
        default="qwen2.5:0.5b-instruct",
        help="Ollama model name.",
    )
    args = parser.parse_args()

    print("[OLLAMA TEST] Direct API checks started\n")
    for index, text in enumerate(SAMPLE_MESSAGES, start=1):
        print(f"[OLLAMA TEST {index}] SMS: {text}")
        try:
            response = call_ollama(args.base_url, args.model, text)
            answer = extract_answer(response)
            print(json.dumps(answer, ensure_ascii=False, indent=2))
            print()
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[OLLAMA TEST {index}] FAILED: {exc}\n", file=sys.stderr)
            raise SystemExit(1) from exc

    print("[OLLAMA TEST] All direct Ollama checks completed successfully.")


if __name__ == "__main__":
    main()
