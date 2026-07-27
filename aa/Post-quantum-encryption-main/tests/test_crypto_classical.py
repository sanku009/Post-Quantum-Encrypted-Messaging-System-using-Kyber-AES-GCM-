"""Unit tests for app.crypto_classical (X25519 + AES-256-GCM)."""
import pytest
from cryptography.exceptions import InvalidTag

from app import crypto_classical


# ─── generate_keypair ─────────────────────────────────────────────────────────

def test_generate_keypair_returns_two_objects():
    priv, pub = crypto_classical.generate_keypair()
    assert priv is not None
    assert pub is not None


def test_public_key_raw_bytes_are_32_bytes():
    _, pub = crypto_classical.generate_keypair()
    assert len(pub.public_bytes_raw()) == 32


def test_keypairs_are_different_each_call():
    _, pub1 = crypto_classical.generate_keypair()
    _, pub2 = crypto_classical.generate_keypair()
    assert pub1.public_bytes_raw() != pub2.public_bytes_raw()


# ─── derive_shared_key ───────────────────────────────────────────────────────

def test_ecdh_produces_same_key_both_sides():
    priv_a, pub_a = crypto_classical.generate_keypair()
    priv_b, pub_b = crypto_classical.generate_keypair()

    key_a = crypto_classical.derive_shared_key(priv_a, pub_b.public_bytes_raw())
    key_b = crypto_classical.derive_shared_key(priv_b, pub_a.public_bytes_raw())

    assert key_a == key_b


def test_derive_shared_key_is_32_bytes():
    priv_a, _ = crypto_classical.generate_keypair()
    _, pub_b = crypto_classical.generate_keypair()
    key = crypto_classical.derive_shared_key(priv_a, pub_b.public_bytes_raw())
    assert len(key) == 32


def test_derive_shared_key_raises_on_wrong_length():
    priv, _ = crypto_classical.generate_keypair()
    with pytest.raises(ValueError):
        crypto_classical.derive_shared_key(priv, b"too_short")


def test_derive_shared_key_raises_on_empty():
    priv, _ = crypto_classical.generate_keypair()
    with pytest.raises(ValueError):
        crypto_classical.derive_shared_key(priv, b"")


# ─── encrypt / decrypt ───────────────────────────────────────────────────────

def test_encrypt_decrypt_roundtrip():
    key = bytes(range(32))
    plaintext = b"Hello, quantum world!"
    ciphertext = crypto_classical.encrypt(key, plaintext)
    assert crypto_classical.decrypt(key, ciphertext) == plaintext


def test_encrypt_produces_different_ciphertext_each_time():
    key = bytes(range(32))
    plaintext = b"same message"
    c1 = crypto_classical.encrypt(key, plaintext)
    c2 = crypto_classical.encrypt(key, plaintext)
    # Different nonces means different ciphertexts
    assert c1 != c2


def test_ciphertext_longer_than_plaintext():
    key = bytes(range(32))
    plaintext = b"short"
    ciphertext = crypto_classical.encrypt(key, plaintext)
    # nonce (12) + data + tag (16)
    assert len(ciphertext) > len(plaintext)


def test_decrypt_wrong_key_raises_invalid_tag():
    key = bytes(range(32))
    wrong_key = bytes([0] * 32)
    plaintext = b"secret"
    ciphertext = crypto_classical.encrypt(key, plaintext)
    with pytest.raises(InvalidTag):
        crypto_classical.decrypt(wrong_key, ciphertext)


def test_decrypt_tampered_ciphertext_raises_invalid_tag():
    key = bytes(range(32))
    ciphertext = crypto_classical.encrypt(key, b"message")
    tampered = bytearray(ciphertext)
    tampered[-1] ^= 0xFF
    with pytest.raises(InvalidTag):
        crypto_classical.decrypt(key, bytes(tampered))


def test_encrypt_empty_plaintext():
    key = bytes(range(32))
    ciphertext = crypto_classical.encrypt(key, b"")
    assert crypto_classical.decrypt(key, ciphertext) == b""


# ─── get_security_level ──────────────────────────────────────────────────────

def test_get_security_level():
    assert crypto_classical.get_security_level() == 128
