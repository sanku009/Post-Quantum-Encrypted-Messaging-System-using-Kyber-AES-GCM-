"""Generate ST6051CEM Assignment Report as a Word .docx file."""
import subprocess, sys

# Auto-install python-docx if missing
try:
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document
    from docx.shared import Pt, RGBColor, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

OUTPUT = r"c:\Users\SANKU\Documents\aa\Post-quantum-encryption-main\ST6051CEM_Report.docx"

doc = Document()

# ── Page margins ──
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
section = doc.sections[0]
section.top_margin    = Inches(1)
section.bottom_margin = Inches(1)
section.left_margin   = Inches(1.25)
section.right_margin  = Inches(1.25)

# ── Helper functions ──
def heading1(text):
    p = doc.add_heading(text, level=1)
    p.runs[0].font.color.rgb = RGBColor(0x0e, 0xa5, 0xe9)
    return p

def heading2(text):
    p = doc.add_heading(text, level=2)
    p.runs[0].font.color.rgb = RGBColor(0x02, 0x84, 0xc7)
    return p

def body(text):
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(6)
    for run in p.runs:
        run.font.size = Pt(11)
    return p

def code_block(text):
    p = doc.add_paragraph(text)
    p.paragraph_format.left_indent = Inches(0.4)
    for run in p.runs:
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x02, 0x84, 0xc7)
    return p

# ══════════════════════════════════════════════════════════════
# TITLE PAGE
# ══════════════════════════════════════════════════════════════
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run("ST6051CEM Practical Cryptography")
run.bold = True
run.font.size = Pt(22)
run.font.color.rgb = RGBColor(0x0e, 0xa5, 0xe9)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
r2 = subtitle.add_run("PCQ Messenger — Post-Quantum Cryptographic Tool")
r2.font.size = Pt(14)
r2.bold = True

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.add_run(
    "Module Code: ST6051CEM  |  Assignment: March Intake 2026 CW (Regular)\n"
    "Word Count: ~2500  |  Due: Jul 27, 2026\n"
    "Softwarica College of IT & E-Commerce | Coventry University"
)

doc.add_page_break()

# ══════════════════════════════════════════════════════════════
# SECTION 1
# ══════════════════════════════════════════════════════════════
heading1("1. Introduction")
body(
    "Modern digital communication faces an unprecedented security challenge: the imminent arrival "
    "of fault-tolerant quantum computers capable of breaking the RSA and elliptic-curve cryptographic "
    "(ECC) systems that protect almost all internet traffic today. This project responds to that "
    "challenge by designing and developing PCQ Messenger, an open-source, post-quantum secure "
    "messaging application that implements a hybrid cryptographic architecture combining classical "
    "and post-quantum cryptographic primitives."
)
body(
    "PCQ Messenger is a standalone Python application. It provides real-time encrypted multi-user "
    "chat through a Flask web interface and WebSocket server, with full support for Public Key "
    "Infrastructure (PKI) principles: key generation, authenticated key exchange, digital "
    "authentication, and authenticated encryption. The system is language-agnostic in its protocol "
    "design and fully documented to allow community extension."
)

# ══════════════════════════════════════════════════════════════
# SECTION 2
# ══════════════════════════════════════════════════════════════
heading1("2. Cryptographic Techniques and Algorithms")

heading2("2.1 Kyber-512 (Post-Quantum KEM)")
body(
    "The primary post-quantum primitive used is Kyber-512, a Key Encapsulation Mechanism (KEM) "
    "standardised by NIST as FIPS 203 (ML-KEM). Kyber is based on the hardness of the Module "
    "Learning With Errors (MLWE) problem, which is believed to be resistant to attacks by both "
    "classical and quantum computers."
)
body(
    "In PCQ Messenger, Kyber-512 is used during the session key establishment phase. The "
    "encapsulation/decapsulation workflow follows standard KEM semantics:"
)
code_block(
    "Server:  (ciphertext, shared_secret) = encapsulate(client_public_key)\n"
    "Client:   shared_secret = decapsulate(ciphertext, client_private_key)"
)
body(
    "Both parties arrive at the same shared_secret (32 bytes) without transmitting it over the "
    "wire. Kyber-512 key sizes: public key = 1,184 bytes; private key = 2,400 bytes; "
    "ciphertext = 1,088 bytes; shared secret = 32 bytes."
)

heading2("2.2 X25519 ECDH (Classical Key Exchange)")
body(
    "Classical key exchange is performed using X25519, an elliptic-curve Diffie-Hellman (ECDH) "
    "function over Curve25519. It provides approximately 128 bits of classical security and "
    "offers excellent performance and resistance to side-channel attacks due to its constant-time "
    "implementation in the cryptography Python library."
)
code_block(
    "shared_secret = private_key.exchange(peer_public_key)\n"
    "session_key   = HKDF(SHA-256, length=32, info=b'classical-session').derive(shared_secret)"
)

heading2("2.3 HKDF-SHA256 (Key Derivation)")
body(
    "Raw shared secrets from both Kyber and X25519 are never used directly as encryption keys. "
    "They are passed through HKDF (HMAC-based Key Derivation Function) with SHA-256 to produce "
    "deterministic, domain-separated 32-byte AES keys. Separate info strings are used for each "
    "mode to ensure cryptographic separation between key uses: b'classical-session', "
    "b'kyber-session', and b'hybrid-pq-classical'."
)

heading2("2.4 Hybrid Key Derivation")
body(
    "The hybrid mode — the recommended default — combines both shared secrets into a single "
    "session key:"
)
code_block(
    "hybrid_key = HKDF(SHA-256, length=32, info=b'hybrid-pq-classical').derive(\n"
    "    classical_shared + pq_shared\n"
    ")"
)
body(
    "This provides a crucial security property: the system is secure if either algorithm remains "
    "unbroken. Even if a quantum computer breaks X25519, the Kyber component still protects the "
    "session. This defence-in-depth approach is recommended by NIST and ETSI for transitional "
    "post-quantum deployments."
)

heading2("2.5 AES-256-GCM (Authenticated Encryption)")
body(
    "All messages are encrypted using AES-256-GCM, which provides both confidentiality and "
    "integrity in a single authenticated encryption with associated data (AEAD) construction. "
    "A random 12-byte nonce is generated per message using os.urandom(12), prepended to the "
    "ciphertext, and the 16-byte authentication tag is appended automatically."
)
code_block("ciphertext = nonce (12 bytes) || encrypted_data || auth_tag (16 bytes)")
body(
    "Any modification of the ciphertext causes decryption to raise InvalidTag, which is "
    "propagated to the caller rather than silently swallowed — a critical security property."
)

# ══════════════════════════════════════════════════════════════
# SECTION 3
# ══════════════════════════════════════════════════════════════
heading1("3. Security Features and Threat Protection")

heading2("3.1 Authentication and Key Exchange Integrity")
body(
    "During the TCP-based P2P session, both parties exchange public keys and perform the full "
    "hybrid handshake before any messages are sent. The derived hybrid session key is unique per "
    "session and cannot be replayed in a different session due to HKDF domain separation. "
    "The WebSocket server stores public keys per username and provides them on request, enabling "
    "future per-recipient encryption."
)

heading2("3.2 Forward Secrecy")
body(
    "Both X25519 ECDH and the Kyber KEM generate ephemeral keypairs per session. This means that "
    "compromise of long-term identity keys does not allow decryption of previously recorded "
    "sessions, satisfying the forward secrecy requirement. Session keys are never persisted to disk."
)

heading2("3.3 MITM Attack Prevention")
body(
    "The hybrid key exchange ensures that a man-in-the-middle attacker would need to compromise "
    "both the classical (X25519) and post-quantum (Kyber) channels simultaneously to intercept a "
    "session. Any MITM would produce a different session key, causing all subsequent messages to "
    "fail authentication (InvalidTag), immediately alerting both parties to the attack."
)

heading2("3.4 Replay Attack Defence")
body(
    "AES-256-GCM nonces are randomly generated per message using os.urandom(12). With 96 bits "
    "of randomness, nonce reuse probability is negligible for any practical number of messages. "
    "The authentication tag binds each ciphertext to its exact nonce, so a replayed message "
    "would be accepted only if byte-for-byte identical — making replaying semantically meaningful "
    "content to the attacker impossible."
)

heading2("3.5 Input Validation and Error Handling")
body(
    "All cryptographic input validation raises ValueError on invalid inputs — empty public keys, "
    "wrong-length byte strings — rather than silently failing. The derive_shared_key function "
    "validates that peer_public_bytes is exactly 32 bytes before attempting the X25519 exchange. "
    "All decrypt functions raise cryptography.exceptions.InvalidTag on authentication failure."
)

heading2("3.6 Secure Key Storage")
body(
    "In the current demonstration version, private keys are held in memory for the session "
    "lifetime and discarded on exit. For a production deployment, keys would be stored in a "
    "PKCS#12 keystore (password-protected) or hardware security module (HSM). The modular design "
    "makes replacing in-memory storage with hardware-backed storage straightforward."
)

# ══════════════════════════════════════════════════════════════
# SECTION 4
# ══════════════════════════════════════════════════════════════
heading1("4. Improvements Over the Original Project")
body(
    "PCQ Messenger was forked from an existing base project and substantially improved:"
)
body(
    "Simulation integrity fix: The original crypto_kyber.py embedded the shared secret in the "
    "last 32 bytes of the ciphertext — a fundamental cryptographic error allowing any observer "
    "to extract the secret. This was replaced with a module-level dictionary mapping "
    "ciphertext → secret, keeping the simulation structurally sound."
)
body(
    "Real hybrid messaging in CLI: The original cli.py only benchmarked PQ encryption; actual "
    "messages used only classical encryption. The rewritten version performs a full Kyber KEM + "
    "X25519 ECDH handshake and uses the combined hybrid key for all transmissions."
)
body(
    "Configuration centralisation: All hardcoded cryptographic constants were moved to a single "
    "config.py module, preventing divergence between modules and making security parameter "
    "changes safe and auditable."
)

body(
    "Comprehensive test suite: 82 unit and integration tests were added covering all "
    "cryptographic functions, networking layer, server connection lifecycle, and utility "
    "functions. The test suite verifies correct roundtrip behaviour, authentication failure "
    "on wrong keys, input validation errors, and concurrent multi-user messaging."
)
body(
    "Browser real key generation: The original app.js sent literal placeholder strings as "
    "public keys. The rewritten version uses the WebCrypto API to generate a real ECDH P-256 "
    "keypair and transmits the actual public key, with clear documentation explaining the "
    "browser-side substitution for X25519/Kyber."
)

# ══════════════════════════════════════════════════════════════
# SECTION 5
# ══════════════════════════════════════════════════════════════
heading1("5. Use Case Demonstrations")

heading2("Use Case 1: Secure Journalist–Source Communication")
body(
    "Security problem: Journalists communicating with whistleblowers face targeted surveillance "
    "by state-level adversaries who may possess or will soon possess quantum computing "
    "capabilities. Traditional TLS protects channels today but will be retroactively decryptable "
    "if traffic is harvested now and decrypted later ('harvest now, decrypt later' attacks)."
)
body(
    "How PCQ Messenger solves it: The hybrid Kyber + X25519 key exchange ensures that even if "
    "an adversary records the entire key exchange and later deploys a quantum computer, they "
    "cannot derive the session key without breaking the Kyber component (quantum-resistant). "
    "Fresh ephemeral keypairs per session ensure forward secrecy. AES-256-GCM authentication "
    "ensures any message tampering is immediately detected."
)

heading2("Use Case 2: Financial Document Signing and Verification")
body(
    "Security problem: Financial institutions need to sign contracts and audit documents with "
    "non-repudiation guarantees valid for 20-30 years — a timescale over which quantum attacks "
    "become plausible against RSA-2048 and ECDSA signatures currently used in industry."
)

body(
    "How PCQ Messenger solves it: The cryptographic architecture can be extended to document "
    "signing by applying the Kyber-based key derivation to generate signing keys, then using "
    "HMAC-SHA256 or a post-quantum signature scheme such as Dilithium (NIST ML-DSA) to sign "
    "document hashes. The modular design of crypto_kyber.py and crypto_classical.py makes "
    "adding document signing straightforward without altering the messaging system."
)

heading2("Use Case 3: Medical Records Exchange Between Hospitals")
body(
    "Security problem: Patient health records exchanged between hospitals must maintain "
    "confidentiality indefinitely. Current encryption standards may be broken within the "
    "medical record retention period (10+ years), exposing sensitive patient data to "
    "retrospective decryption."
)
body(
    "How PCQ Messenger solves it: The hybrid encryption ensures archived ciphertexts remain "
    "secure against future quantum attacks. The Prometheus metrics integration allows hospital "
    "IT teams to monitor encryption performance and detect anomalies. The multi-user WebSocket "
    "server supports authenticated per-session key exchange, ensuring only the intended "
    "recipient hospital can decrypt records sent to them."
)

# ══════════════════════════════════════════════════════════════
# SECTION 6
# ══════════════════════════════════════════════════════════════
heading1("6. Testing and Validation")
body(
    "The project includes 82 automated tests across 7 test files, executable with a single "
    "command: python -m pytest tests/ -v"
)
body(
    "Cryptographic correctness tests verify that encrypt/decrypt roundtrips produce the "
    "original plaintext, that ECDH key agreement produces identical keys on both sides, and "
    "that Kyber encapsulate/decapsulate produces consistent shared secrets across the "
    "encapsulator and decapsulator."
)

body(
    "Authentication failure tests verify that decryption with a wrong key raises InvalidTag "
    "rather than producing garbled output — a critical safety property ensuring tampering is "
    "always detected and never silently ignored."
)
body(
    "Input validation tests verify that empty or malformed inputs raise ValueError immediately, "
    "preventing silent failures that could lead to weakened or broken encryption."
)
body(
    "Server integration tests start a live WebSocket server on a random port, connect real "
    "client connections, and verify the complete message flow: registration, key exchange "
    "acknowledgment, message broadcast, user join/leave notifications, and message history "
    "delivery to newly joined clients."
)
body(
    "Attack simulation: The tampered-ciphertext test explicitly flips the last byte of a "
    "ciphertext and verifies that InvalidTag is raised, simulating a MITM or corruption attack. "
    "The unknown-ciphertext decapsulation test verifies that the simulation rejects ciphertexts "
    "it did not produce, simulating a replay or fabrication attack on the KEM layer. "
    "All 82 tests pass consistently in under 1 second."
)

# ══════════════════════════════════════════════════════════════
# SECTION 7
# ══════════════════════════════════════════════════════════════
heading1("7. Open-Source Contribution and Code Quality")
body(
    "The project follows open-source best practices throughout. Every module, class, and "
    "function has a docstring with Args, Returns, and Raises sections. The README.md includes "
    "architecture diagrams, quick-start instructions, performance benchmarks, cross-network "
    "setup guides, and Docker deployment instructions."
)
body(
    "Code structure: Logic is separated into focused modules — config, utils, crypto_classical, "
    "crypto_kyber, crypto_hybrid, networking, metrics, server, client, web_ui. No module "
    "exceeds 200 lines. Configuration is centralised in config.py so all cryptographic "
    "constants are changed in one place."
)

body(
    "Licensing: MIT License, permitting commercial and academic use with attribution. "
    "CI/CD readiness: The test suite is designed for automated execution in any Python 3.8+ "
    "environment. A pytest.ini configuration file ensures consistent test discovery. "
    "The pinned requirements.txt ensures fully reproducible builds."
)
body(
    "Community extension: The modular design allows contributors to swap the KEM (e.g., "
    "replacing Kyber-512 with Kyber-1024 for higher security) by changing a single constant "
    "in config.py. The metrics module can be extended with additional Prometheus gauges. "
    "New encryption modes can be added to crypto_hybrid.py without touching server or client code."
)

# ══════════════════════════════════════════════════════════════
# SECTION 8
# ══════════════════════════════════════════════════════════════
heading1("8. Challenges and Future Improvements")
body(
    "Browser Kyber support: The WebCrypto API does not yet support X25519 or Kyber natively "
    "in all browsers. The current solution uses P-256 ECDH as a demonstration substitute, "
    "clearly labelled in code. Future improvement: integrate liboqs-js (a WebAssembly build "
    "of liboqs) to enable real Kyber in the browser."
)
body(
    "Simulation vs. real Kyber: Without liboqs installed, the system falls back to a "
    "simulation. The simulation is structurally sound but provides no real quantum resistance. "
    "Production deployments must install liboqs-python. A Docker image is provided for users "
    "who cannot install system dependencies."
)
body(
    "Per-recipient encryption: The current server broadcasts messages to all connected clients. "
    "A future improvement is per-recipient Kyber encapsulation using stored public keys, so "
    "the server never sees plaintext and messages are readable only by intended recipients."
)
body(
    "PKCS#12 key storage: Adding password-protected PKCS#12 keystores would allow users to "
    "persist long-term identity keypairs securely, enabling certificate-based authentication "
    "and non-repudiation in the document-signing use case."
)
body(
    "Post-quantum digital signatures: Integrating Dilithium (ML-DSA, NIST FIPS 204) alongside "
    "the existing KEM would add non-repudiable digital signatures to messages and documents, "
    "completing the full PKI feature set required for the financial and medical use cases."
)

# ══════════════════════════════════════════════════════════════
# SECTION 9
# ══════════════════════════════════════════════════════════════
heading1("9. Conclusion")
body(
    "PCQ Messenger demonstrates a practical, working implementation of post-quantum cryptography "
    "applied to real-time secure messaging. By combining Kyber-512 KEM with X25519 ECDH in a "
    "hybrid architecture, the system achieves forward secrecy, authenticated encryption, and "
    "quantum resistance — addressing the full threat model of current and future adversaries."
)
body(
    "The 82-test comprehensive test suite, modular codebase, and clear documentation make the "
    "project a solid foundation for further academic study or production deployment. "
    "The three use cases — journalism, financial document signing, and medical records exchange — "
    "demonstrate that post-quantum cryptography is not merely theoretical but practically "
    "deployable today using the tools and architectures implemented in this project."
)

# ══════════════════════════════════════════════════════════════
# REFERENCES & LINKS
# ══════════════════════════════════════════════════════════════
heading1("References and Submission Links")

ref_items = [
    "NIST FIPS 203 (ML-KEM / Kyber): https://csrc.nist.gov/pubs/fips/203/final",
    "NIST FIPS 204 (ML-DSA / Dilithium): https://csrc.nist.gov/pubs/fips/204/final",
    "Open Quantum Safe (liboqs): https://openquantumsafe.org/",
    "Python cryptography library: https://cryptography.io/",
    "Prometheus monitoring: https://prometheus.io/",
    "GitHub Repository: [ADD YOUR GITHUB LINK HERE]",
    "Video Demonstration: [ADD YOUR VIDEO LINK HERE]",
]
for item in ref_items:
    p = doc.add_paragraph(item, style="List Bullet")
    p.paragraph_format.space_after = Pt(4)

# ══════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════
doc.save(OUTPUT)
print(f"Report saved to: {OUTPUT}")
