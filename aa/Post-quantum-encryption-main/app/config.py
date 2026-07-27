"""
Centralized configuration for PCQ Messenger.
All tuneable constants live here so modules import from one place.
"""

# Network defaults
DEFAULT_HOST: str = "0.0.0.0"
DEFAULT_PORT: int = 8080
DEFAULT_METRICS_PORT: int = 9090
DEFAULT_WEB_PORT: int = 5000

# Chat settings
MAX_HISTORY: int = 100

# Kyber KEM algorithm name (used by liboqs)
KEM_ALGORITHM: str = "Kyber512"

# AES-GCM key size in bytes (256-bit)
AES_KEY_SIZE: int = 32

# HKDF info strings (must match between encryptor and decryptor)
HKDF_INFO_CLASSICAL: bytes = b"classical-session"
HKDF_INFO_PQ: bytes = b"kyber-session"
HKDF_INFO_HYBRID: bytes = b"hybrid-pq-classical"

# AES-GCM nonce size in bytes
NONCE_SIZE: int = 12

# X25519 public key length when hex-encoded (32 raw bytes → 64 hex chars)
PUBLIC_KEY_HEX_LENGTH_X25519: int = 64
