"""Unit tests for app.utils utility functions."""
import pytest
from app import utils


# ─── safe_decode ─────────────────────────────────────────────────────────────

def test_safe_decode_valid_utf8():
    assert utils.safe_decode(b"hello world") == "hello world"


def test_safe_decode_empty_bytes():
    assert utils.safe_decode(b"") == ""


def test_safe_decode_invalid_bytes_does_not_raise():
    result = utils.safe_decode(b"\xff\xfe invalid utf-8")
    # Should not raise; returns repr
    assert isinstance(result, str)


def test_safe_decode_custom_encoding():
    latin = "café".encode("latin-1")
    assert utils.safe_decode(latin, encoding="latin-1") == "café"


def test_safe_decode_wrong_encoding_returns_repr():
    latin = "café".encode("latin-1")
    # Decoding latin-1 bytes as utf-8 may fail on some systems; either way no exception
    result = utils.safe_decode(latin, encoding="utf-8")
    assert isinstance(result, str)


# ─── truncate_key_display ────────────────────────────────────────────────────

def test_truncate_key_display_ends_with_ellipsis():
    key = b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a"
    result = utils.truncate_key_display(key)
    assert result.endswith("...")


def test_truncate_key_display_default_n8():
    key = bytes(range(16))
    result = utils.truncate_key_display(key)
    # 8 bytes = 16 hex chars + "..."
    assert result == "000102030405060708090a0b0c0d0e0f"[:16] + "..."


def test_truncate_key_display_custom_n():
    key = bytes(range(8))
    result = utils.truncate_key_display(key, n=4)
    assert result == "00010203" + "..."


def test_truncate_key_display_returns_lowercase_hex():
    key = b"\xab\xcd\xef"
    result = utils.truncate_key_display(key, n=3)
    assert result == "abcdef..."


# ─── timestamp_now ───────────────────────────────────────────────────────────

def test_timestamp_now_returns_string():
    ts = utils.timestamp_now()
    assert isinstance(ts, str)


def test_timestamp_now_iso_format():
    ts = utils.timestamp_now()
    # ISO-8601 format contains a 'T' separator
    assert "T" in ts


def test_timestamp_now_changes():
    import time
    ts1 = utils.timestamp_now()
    time.sleep(0.01)
    ts2 = utils.timestamp_now()
    assert ts1 != ts2


# ─── format_message_for_display ──────────────────────────────────────────────

def test_format_message_basic():
    data = {"from": "Alice", "message": "Hello!", "encryption_mode": "hybrid"}
    result = utils.format_message_for_display(data)
    assert result == "[Alice] (hybrid): Hello!"


def test_format_message_pq_mode():
    data = {"from": "Bob", "message": "Hi", "encryption_mode": "pq"}
    result = utils.format_message_for_display(data)
    assert result == "[Bob] (pq): Hi"


def test_format_message_missing_keys_defaults():
    result = utils.format_message_for_display({})
    assert "unknown" in result
    assert isinstance(result, str)


def test_format_message_empty_message():
    data = {"from": "Alice", "message": "", "encryption_mode": "classical"}
    result = utils.format_message_for_display(data)
    assert "[Alice] (classical): " == result
