"""
Hybrid Encryption combining Classical and Post-Quantum cryptography.
Provides defense-in-depth: secure if EITHER algorithm remains unbroken.
"""
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

from app import config, crypto_classical, crypto_kyber


def generate_keypairs() -> dict:
    """
    Generate both classical (X25519) and PQ (Kyber) keypairs.

    Returns:
        dict: {
            'classical': (private_key, public_key),
            'pq': (private_key: bytes, public_key: bytes)
        }
    """
    c_priv, c_pub = crypto_classical.generate_keypair()
    pq_priv, pq_pub = crypto_kyber.generate_keypair()
    return {
        "classical": (c_priv, c_pub),
        "pq": (pq_priv, pq_pub),
    }


def derive_hybrid_key(classical_shared: bytes, pq_shared: bytes) -> bytes:
    """
    Combine classical and PQ shared secrets into a single hybrid key.

    Security property: secure if EITHER algorithm remains unbroken.

    Args:
        classical_shared: Shared secret from X25519 ECDH.
        pq_shared: Shared secret from Kyber KEM.

    Returns:
        bytes: 32-byte hybrid encryption key.
    """
    combined = classical_shared + pq_shared
    return HKDF(
        algorithm=hashes.SHA256(),
        length=config.AES_KEY_SIZE,
        salt=None,
        info=config.HKDF_INFO_HYBRID,
    ).derive(combined)


def encrypt(hybrid_key: bytes, plaintext: bytes) -> bytes:
    """
    Encrypt *plaintext* using the hybrid key (AES-256-GCM).

    Args:
        hybrid_key: Key from :func:`derive_hybrid_key`.
        plaintext: Message to encrypt.

    Returns:
        bytes: Encrypted ciphertext.
    """
    return crypto_classical.encrypt(hybrid_key, plaintext)


def decrypt(hybrid_key: bytes, ciphertext: bytes) -> bytes:
    """
    Decrypt *ciphertext* using the hybrid key.

    Args:
        hybrid_key: Key from :func:`derive_hybrid_key`.
        ciphertext: Encrypted message.

    Returns:
        bytes: Decrypted plaintext.

    Raises:
        cryptography.exceptions.InvalidTag: On authentication failure.
    """
    return crypto_classical.decrypt(hybrid_key, ciphertext)


def get_security_level() -> int:
    """
    Return the effective security level of hybrid encryption.

    Hybrid security is at least as strong as the stronger algorithm.

    Returns:
        int: Security level in bits.
    """
    return max(
        crypto_classical.get_security_level(),
        crypto_kyber.get_security_level(),
    )
