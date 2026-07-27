"""Unit tests for app.crypto_hybrid (Hybrid X25519 + Kyber encryption)."""
import pytest
from cryptography.exceptions import InvalidTag

from app import crypto_hybrid


# ─── generate_keypairs ───────────────────────────────────────────────────────

def test_generate_keypairs_returns_dict():
    result = crypto_hybrid.generate_keypairs()
    assert isinstance(result, dict)


def test_generate_keypairs_has_classical_and_pq():
    result = crypto_hybrid.generate_keypairs()
    assert "classical" in result
    assert "pq" in result


def test_generate_keypairs_classical_is_tuple_of_two():
    result = crypto_hybrid.generate_keypairs()
    priv, pub = result["classical"]
    assert priv is not None
    assert pub is not None


def test_generate_keypairs_pq_is_bytes_tuple():
    result = crypto_hybrid.generate_keypairs()
    priv, pub = result["pq"]
    assert isinstance(priv, bytes)
    assert isinstance(pub, bytes)


# ─── derive_hybrid_key ───────────────────────────────────────────────────────

def test_derive_hybrid_key_returns_32_bytes():
    key = crypto_hybrid.derive_hybrid_key(b"\xaa" * 32, b"\xbb" * 32)
    assert len(key) == 32


def test_derive_hybrid_key_is_deterministic():
    c = b"\x11" * 32
    pq = b"\x22" * 32
    assert crypto_hybrid.derive_hybrid_key(c, pq) == crypto_hybrid.derive_hybrid_key(c, pq)


def test_derive_hybrid_key_changes_with_different_inputs():
    key1 = crypto_hybrid.derive_hybrid_key(b"\x01" * 32, b"\x02" * 32)
    key2 = crypto_hybrid.derive_hybrid_key(b"\x03" * 32, b"\x04" * 32)
    assert key1 != key2


def test_derive_hybrid_key_classical_component_matters():
    pq = b"\xcc" * 32
    k1 = crypto_hybrid.derive_hybrid_key(b"\xaa" * 32, pq)
    k2 = crypto_hybrid.derive_hybrid_key(b"\xbb" * 32, pq)
    assert k1 != k2


def test_derive_hybrid_key_pq_component_matters():
    classical = b"\xdd" * 32
    k1 = crypto_hybrid.derive_hybrid_key(classical, b"\xaa" * 32)
    k2 = crypto_hybrid.derive_hybrid_key(classical, b"\xbb" * 32)
    assert k1 != k2


# ─── encrypt / decrypt ───────────────────────────────────────────────────────

def test_encrypt_decrypt_roundtrip():
    key = crypto_hybrid.derive_hybrid_key(b"\x01" * 32, b"\x02" * 32)
    plaintext = b"hybrid encrypted message"
    ciphertext = crypto_hybrid.encrypt(key, plaintext)
    assert crypto_hybrid.decrypt(key, ciphertext) == plaintext


def test_encrypt_decrypt_empty_message():
    key = crypto_hybrid.derive_hybrid_key(b"\x03" * 32, b"\x04" * 32)
    ciphertext = crypto_hybrid.encrypt(key, b"")
    assert crypto_hybrid.decrypt(key, ciphertext) == b""


def test_decrypt_wrong_key_raises_invalid_tag():
    key = crypto_hybrid.derive_hybrid_key(b"\x05" * 32, b"\x06" * 32)
    wrong = crypto_hybrid.derive_hybrid_key(b"\x07" * 32, b"\x08" * 32)
    ciphertext = crypto_hybrid.encrypt(key, b"secret")
    with pytest.raises(InvalidTag):
        crypto_hybrid.decrypt(wrong, ciphertext)


# ─── get_security_level ──────────────────────────────────────────────────────

def test_get_security_level_at_least_128():
    assert crypto_hybrid.get_security_level() >= 128


def test_get_security_level_is_integer():
    assert isinstance(crypto_hybrid.get_security_level(), int)
