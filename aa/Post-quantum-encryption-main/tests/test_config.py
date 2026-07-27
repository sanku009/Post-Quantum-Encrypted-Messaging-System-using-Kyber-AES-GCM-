"""Unit tests for app.config constants."""
import pytest
from app import config


def test_default_host_is_string():
    assert isinstance(config.DEFAULT_HOST, str)


def test_default_port():
    assert config.DEFAULT_PORT == 8080


def test_default_metrics_port():
    assert config.DEFAULT_METRICS_PORT == 9090


def test_default_web_port():
    assert config.DEFAULT_WEB_PORT == 5000


def test_max_history():
    assert config.MAX_HISTORY == 100


def test_kem_algorithm():
    assert config.KEM_ALGORITHM == "Kyber512"


def test_aes_key_size():
    assert config.AES_KEY_SIZE == 32


def test_nonce_size():
    assert config.NONCE_SIZE == 12


def test_hkdf_infos_are_bytes():
    assert isinstance(config.HKDF_INFO_CLASSICAL, bytes)
    assert isinstance(config.HKDF_INFO_PQ, bytes)
    assert isinstance(config.HKDF_INFO_HYBRID, bytes)


def test_hkdf_infos_are_distinct():
    infos = {config.HKDF_INFO_CLASSICAL, config.HKDF_INFO_PQ, config.HKDF_INFO_HYBRID}
    assert len(infos) == 3, "All three HKDF info strings must be distinct"


def test_public_key_hex_length():
    assert config.PUBLIC_KEY_HEX_LENGTH_X25519 == 64
