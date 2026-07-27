"""
Real Kyber-512 Post-Quantum Cryptography Implementation
Uses liboqs for production-grade quantum-resistant encryption.
"""
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

from app import config

# Try to import liboqs, fall back to simulation if not available
try:
    import oqs
    LIBOQS_AVAILABLE = True
except ImportError:
    LIBOQS_AVAILABLE = False
    print("⚠️  Warning: liboqs not available. Using simulated Kyber for demonstration.")
    print("   For production use with REAL quantum resistance, use Docker:")
    print("   docker-compose -f docker-compose-full.yml up")
    import hashlib

# Module-level dict mapping ciphertext -> shared_secret for simulation mode.
# This replaces the insecure practice of embedding the secret in the ciphertext.
_simulated_secrets: dict[bytes, bytes] = {}


def generate_keypair() -> tuple[bytes, bytes]:
    """
    Generate a Kyber-512 keypair for key encapsulation.

    Returns:
        tuple: (private_key: bytes, public_key: bytes)
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(config.KEM_ALGORITHM)
        public_key = kem.generate_keypair()
        private_key = kem.export_secret_key()
        return private_key, public_key
    else:
        # Simulated sizes matching real Kyber-512
        public_key = os.urandom(1184)
        private_key = os.urandom(2400)
        return private_key, public_key


def encapsulate(peer_public_key: bytes) -> tuple[bytes, bytes]:
    """
    Encapsulate a shared secret using peer's public key.

    Args:
        peer_public_key: The recipient's Kyber public key.

    Returns:
        tuple: (ciphertext: bytes, shared_secret: bytes)

    Raises:
        ValueError: If peer_public_key is empty.
    """
    if not peer_public_key:
        raise ValueError("peer_public_key must not be empty")

    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(config.KEM_ALGORITHM)
        ciphertext, shared_secret = kem.encap_secret(peer_public_key)
        return ciphertext, shared_secret
    else:
        shared_secret = os.urandom(32)
        # Build a deterministic 1088-byte ciphertext from the public key hash
        ciphertext = hashlib.sha512(peer_public_key).digest() * 17 + os.urandom(1088 - 17 * 64)
        ciphertext = ciphertext[:1088]
        # Store the mapping so decapsulate can retrieve the secret
        _simulated_secrets[ciphertext] = shared_secret
        return ciphertext, shared_secret


def decapsulate(ciphertext: bytes, private_key: bytes) -> bytes:
    """
    Decapsulate the shared secret using private key.

    Args:
        ciphertext: The encapsulated key from encapsulate().
        private_key: Our Kyber private key.

    Returns:
        bytes: The shared secret.

    Raises:
        ValueError: If ciphertext is empty or not recognized (simulation mode).
    """
    if not ciphertext:
        raise ValueError("ciphertext must not be empty")

    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(config.KEM_ALGORITHM, secret_key=private_key)
        return kem.decap_secret(ciphertext)
    else:
        if ciphertext not in _simulated_secrets:
            raise ValueError("Unknown ciphertext — cannot decapsulate in simulation mode")
        return _simulated_secrets[ciphertext]


def derive_session_key(shared_secret: bytes) -> bytes:
    """
    Derive a 256-bit AES key from the Kyber shared secret.

    Args:
        shared_secret: The shared secret from encapsulate/decapsulate.

    Returns:
        bytes: 32-byte AES-256 key.
    """
    return HKDF(
        algorithm=hashes.SHA256(),
        length=config.AES_KEY_SIZE,
        salt=None,
        info=config.HKDF_INFO_PQ,
    ).derive(shared_secret)


def encrypt_msg(key: bytes, plaintext: bytes) -> bytes:
    """
    Encrypt a message using AES-GCM with the derived session key.

    Args:
        key: 32-byte encryption key (from derive_session_key).
        plaintext: Message to encrypt.

    Returns:
        bytes: nonce (12 bytes) + ciphertext + auth tag.
    """
    aes = AESGCM(key)
    nonce = os.urandom(config.NONCE_SIZE)
    return nonce + aes.encrypt(nonce, plaintext, None)


def decrypt_msg(key: bytes, ciphertext: bytes) -> bytes:
    """
    Decrypt a message encrypted with encrypt_msg.

    Args:
        key: 32-byte encryption key.
        ciphertext: Encrypted message from encrypt_msg.

    Returns:
        bytes: Decrypted plaintext.

    Raises:
        cryptography.exceptions.InvalidTag: On authentication failure.
    """
    aes = AESGCM(key)
    nonce, data = ciphertext[:config.NONCE_SIZE], ciphertext[config.NONCE_SIZE:]
    return aes.decrypt(nonce, data, None)


def get_key_sizes() -> dict:
    """
    Get the key and ciphertext sizes for Kyber-512.

    Returns:
        dict: Sizes in bytes.
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(config.KEM_ALGORITHM)
        return {
            "public_key": kem.details["length_public_key"],
            "private_key": kem.details["length_secret_key"],
            "ciphertext": kem.details["length_ciphertext"],
            "shared_secret": kem.details["length_shared_secret"],
        }
    else:
        return {
            "public_key": 1184,
            "private_key": 2400,
            "ciphertext": 1088,
            "shared_secret": 32,
        }


def get_security_level() -> int:
    """
    Get the security level of Kyber-512.

    Returns:
        int: Security level in bits (128 for Kyber-512).
    """
    return 128


def is_real_kyber() -> bool:
    """Check if using real liboqs implementation."""
    return LIBOQS_AVAILABLE
