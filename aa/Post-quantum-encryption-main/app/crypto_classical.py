"""
Classical (X25519 + AES-GCM) Cryptography.
Provides forward secrecy and authenticated encryption.
"""
import os

from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app import config


def generate_keypair():
    """
    Generate an X25519 keypair for ECDH key exchange.

    Returns:
        tuple: (private_key: X25519PrivateKey, public_key: X25519PublicKey)
    """
    priv = x25519.X25519PrivateKey.generate()
    return priv, priv.public_key()


def derive_shared_key(private_key, peer_public_bytes: bytes) -> bytes:
    """
    Derive a shared symmetric key using X25519 ECDH.

    Args:
        private_key: Our X25519PrivateKey.
        peer_public_bytes: Peer's raw 32-byte public key.

    Returns:
        bytes: 32-byte AES key derived via HKDF-SHA256.

    Raises:
        ValueError: If peer_public_bytes is not exactly 32 bytes.
    """
    if len(peer_public_bytes) != 32:
        raise ValueError(
            f"peer_public_bytes must be exactly 32 bytes, got {len(peer_public_bytes)}"
        )
    peer_pub = x25519.X25519PublicKey.from_public_bytes(peer_public_bytes)
    shared = private_key.exchange(peer_pub)
    return HKDF(
        algorithm=hashes.SHA256(),
        length=config.AES_KEY_SIZE,
        salt=None,
        info=config.HKDF_INFO_CLASSICAL,
    ).derive(shared)


def encrypt(key: bytes, plaintext: bytes) -> bytes:
    """
    Encrypt *plaintext* using AES-256-GCM.

    Args:
        key: 32-byte encryption key.
        plaintext: Data to encrypt.

    Returns:
        bytes: nonce (12 bytes) + ciphertext + auth tag.
    """
    aes = AESGCM(key)
    nonce = os.urandom(config.NONCE_SIZE)
    return nonce + aes.encrypt(nonce, plaintext, None)


def decrypt(key: bytes, ciphertext: bytes) -> bytes:
    """
    Decrypt AES-256-GCM ciphertext produced by :func:`encrypt`.

    Args:
        key: 32-byte encryption key.
        ciphertext: Encrypted data (nonce prepended).

    Returns:
        bytes: Decrypted plaintext.

    Raises:
        cryptography.exceptions.InvalidTag: On authentication failure.
    """
    aes = AESGCM(key)
    nonce, data = ciphertext[:config.NONCE_SIZE], ciphertext[config.NONCE_SIZE:]
    return aes.decrypt(nonce, data, None)


def get_security_level() -> int:
    """
    Return the classical security level of X25519.

    Returns:
        int: 128 (bits of classical security).
    """
    return 128
