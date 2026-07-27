"""
Shared utility functions for PCQ Messenger.
"""
from __future__ import annotations

import datetime
from typing import Any


def safe_decode(data: bytes, encoding: str = "utf-8") -> str:
    """
    Decode bytes to string, falling back to repr on encoding errors.

    Args:
        data: Raw bytes to decode.
        encoding: Target encoding (default utf-8).

    Returns:
        Decoded string or repr(data) on failure.
    """
    try:
        return data.decode(encoding)
    except (UnicodeDecodeError, AttributeError):
        return repr(data)


def truncate_key_display(key: bytes, n: int = 8) -> str:
    """
    Return the first *n* bytes of *key* as a lowercase hex string followed by '...'.

    Useful for logging public keys without printing the full value.

    Args:
        key: Bytes to display.
        n: How many leading bytes to show.

    Returns:
        Hex prefix string, e.g. ``'0a1b2c3d...'``.
    """
    return key[:n].hex() + "..."


def timestamp_now() -> str:
    """
    Return the current UTC time as an ISO-8601 string.

    Returns:
        e.g. ``'2024-01-15T12:34:56.789012'``
    """
    return datetime.datetime.utcnow().isoformat()


def format_message_for_display(data: dict[str, Any]) -> str:
    """
    Format a message dict for human-readable display.

    Expected keys: 'from', 'message', 'encryption_mode'.
    Missing keys are replaced with sensible defaults.

    Args:
        data: Message dictionary from the server.

    Returns:
        Formatted string like ``'[Alice] (hybrid): Hello world'``.
    """
    sender = data.get("from", "unknown")
    message = data.get("message", "")
    mode = data.get("encryption_mode", "unknown")
    return f"[{sender}] ({mode}): {message}"
