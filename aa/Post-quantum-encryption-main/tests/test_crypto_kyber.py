"""Unit tests for app.crypto_kyber (Kyber-512 / simulated KEM + AES-GCM)."""
import pytest
from cryptography.exceptions import InvalidTag

from app import crypto_kyber


# ─── generate_keypair ─────────────────────────────────────────────────────────

def test_generate_keypair_returns_bytes_tuple():
    priv, pub = crypto_kyber.generate_keypair()
    assert isinstance(priv, bytes)
    assert isinstance(pub, bytes)


def test_public_key_is_1184_bytes_simulation():
    if crypto_kyber.is_real_kyber():
        pytest.skip("Using real liboqs — size validated by library")
    _, pub = crypto_kyber.generate_keypair()
    assert len(pub) == 1184


def test_private_key_is_2400_bytes_simulation():
    if crypto_kyber.is_real_kyber():
        pytest.skip("Using real liboqs — size validated by library")
    priv, _ = crypto_kyber.generate_keypair()
    assert len(priv) == 2400


def test_keypairs_different_each_call():
    _, pub1 = crypto_kyber.generate_keypair()
    _, pub2 = crypto_kyber.generate_keypair()
    assert pub1 != pub2


# ─── encapsulate ─────────────────────────────────────────────────────────────

def test_encapsulate_returns_bytes_tuple():
    _, pub = crypto_kyber.generate_keypair()
    ct, ss = crypto_kyber.encapsulate(pub)
    assert isinstance(ct, bytes)
    assert isinstance(ss, bytes)


def test_encapsulate_shared_secret_is_32_bytes():
    _, pub = crypto_kyber.generate_keypair()
    _, ss = crypto_kyber.encapsulate(pub)
    assert len(ss) == 32


def test_encapsulate_raises_on_empty_key():
    with pytest.raises(ValueError):
        crypto_kyber.encapsulate(b"")


# ─── decapsulate ─────────────────────────────────────────────────────────────

def test_decapsulate_roundtrip():
    priv, pub = crypto_kyber.generate_keypair()
    ct, ss_enc = crypto_kyber.encapsulate(pub)
    ss_dec = crypto_kyber.decapsulate(ct, priv)
    assert ss_enc == ss_dec


def test_decapsulate_raises_on_empty_ciphertext():
    priv, _ = crypto_kyber.generate_keypair()
    with pytest.raises(ValueError):
        crypto_kyber.decapsulate(b"", priv)


def test_decapsulate_unknown_ciphertext_raises_simulation():
    if crypto_kyber.is_real_kyber():
        pytest.skip("Real liboqs handles unknown ciphertext differently")
    priv, _ = crypto_kyber.generate_keypair()
    with pytest.raises(ValueError):
        crypto_kyber.decapsulate(b"\x00" * 1088, priv)


# ─── derive_session_key ──────────────────────────────────────────────────────

def test_derive_session_key_is_32_bytes():
    shared_secret = b"\xaa" * 32
    key = crypto_kyber.derive_session_key(shared_secret)
    assert len(key) == 32


def test_derive_session_key_is_deterministic():
    shared_secret = b"\xbb" * 32
    assert crypto_kyber.derive_session_key(shared_secret) == crypto_kyber.derive_session_key(shared_secret)


# ─── encrypt_msg / decrypt_msg ───────────────────────────────────────────────

def test_encrypt_decrypt_roundtrip():
    key = bytes(range(32))
    plaintext = b"quantum-resistant message"
    ciphertext = crypto_kyber.encrypt_msg(key, plaintext)
    assert crypto_kyber.decrypt_msg(key, ciphertext) == plaintext


def test_decrypt_wrong_key_raises_invalid_tag():
    key = bytes(range(32))
    wrong_key = bytes([0xFF] * 32)
    ciphertext = crypto_kyber.encrypt_msg(key, b"secret")
    with pytest.raises(InvalidTag):
        crypto_kyber.decrypt_msg(wrong_key, ciphertext)


def test_encrypt_produces_different_ciphertext_each_time():
    key = bytes(range(32))
    c1 = crypto_kyber.encrypt_msg(key, b"same")
    c2 = crypto_kyber.encrypt_msg(key, b"same")
    assert c1 != c2


# ─── get_key_sizes ───────────────────────────────────────────────────────────

def test_get_key_sizes_has_required_keys():
    sizes = crypto_kyber.get_key_sizes()
    for k in ("public_key", "private_key", "ciphertext", "shared_secret"):
        assert k in sizes
        assert isinstance(sizes[k], int)
        assert sizes[k] > 0


# ─── get_security_level ──────────────────────────────────────────────────────

def test_get_security_level():
    assert crypto_kyber.get_security_level() == 128
