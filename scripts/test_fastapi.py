"""Terminal script for testing the FastAPI proxy service from the host machine."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List
from urllib import error, request


SAMPLE_MESSAGES: List[str] = [
    "Your account is suspended. Verify your details at this link now.",
    "Hey, can you send me the notes from today's lecture?",
    "Congratulations! You have been selected for a cash reward.",
    "Dinner at 19:00 still works for you?",
    "Final notice: your package could not be delivered. Update your address now.",
    "Thanks for the reminder. I will call you after lunch.",
]


def call_fastapi(base_url: str, text: str) -> Dict[str, Any]:
    """Send one SMS message to the FastAPI classifier and return the JSON response.

    Args:
        base_url: Base URL of the FastAPI service.
        text: SMS text to classify.

    Returns:
        Decoded JSON response from FastAPI.
    """
    payload = json.dumps({"text": text}).encode("utf-8")
    req = request.Request(
        f"{base_url}/classify",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    """Run several proxy-service checks and print structured answers."""
    parser = argparse.ArgumentParser(description="Test the FastAPI proxy service.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="Base URL of the FastAPI service.",
    )
    args = parser.parse_args()

    print("[FASTAPI TEST] Proxy API checks started\n")
    for index, text in enumerate(SAMPLE_MESSAGES, start=1):
        print(f"[FASTAPI TEST {index}] SMS: {text}")
        try:
            response = call_fastapi(args.base_url, text)
            print(json.dumps(response, ensure_ascii=False, indent=2))
            print()
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[FASTAPI TEST {index}] FAILED: {exc}\n", file=sys.stderr)
            raise SystemExit(1) from exc

    print("[FASTAPI TEST] All FastAPI proxy checks completed successfully.")


if __name__ == "__main__":
    main()
