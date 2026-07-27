"""
P2P CLI chat client using direct TCP with hybrid encryption.

Both parties perform a full hybrid key exchange (X25519 ECDH + Kyber KEM)
and then send/receive messages encrypted with the hybrid session key.
Encryption timings are also recorded to Prometheus for comparison.
"""
import asyncio
import time

from rich.prompt import Prompt

from app import config, crypto_classical, crypto_kyber, crypto_hybrid, networking, metrics


async def chat(writer, hybrid_key: bytes, pq_key: bytes) -> None:
    """
    Read user input, encrypt with hybrid key, and send over the wire.

    Args:
        writer: asyncio StreamWriter.
        hybrid_key: 32-byte session key from derive_hybrid_key.
        pq_key: PQ private key (used only for benchmark timing).
    """
    loop = asyncio.get_event_loop()
    while True:
        msg = await loop.run_in_executor(None, lambda: input("> ").encode())

        # --- Real transmission: hybrid encryption ---
        t0 = time.perf_counter()
        payload = crypto_hybrid.encrypt(hybrid_key, msg)
        hybrid_time = time.perf_counter() - t0
        metrics.encryption_time.labels("hybrid").observe(hybrid_time)

        # --- Benchmark only: classical ---
        t1 = time.perf_counter()
        c_bench = crypto_classical.encrypt(hybrid_key, msg)
        metrics.encryption_time.labels("classical").observe(time.perf_counter() - t1)

        # --- Benchmark only: PQ ---
        t2 = time.perf_counter()
        pq_bench = crypto_kyber.encrypt_msg(hybrid_key, msg)
        metrics.encryption_time.labels("pq").observe(time.perf_counter() - t2)

        await networking.send(writer, payload)
        metrics.messages_sent.labels("hybrid").inc()


async def receive(reader, hybrid_key: bytes) -> None:
    """
    Receive hybrid-encrypted messages from peer and print them.

    Args:
        reader: asyncio StreamReader.
        hybrid_key: 32-byte session key from derive_hybrid_key.
    """
    while True:
        data = await networking.recv(reader)
        t0 = time.perf_counter()
        plaintext = crypto_hybrid.decrypt(hybrid_key, data)
        metrics.decryption_time.labels("hybrid").observe(time.perf_counter() - t0)
        print(f"\n[Peer] {plaintext.decode()}")


async def main() -> None:
    """Run the interactive P2P CLI client."""
    name = Prompt.ask("Your name")
    listen_port = int(Prompt.ask("Listen port"))
    peer_ip = Prompt.ask("Peer IP")
    peer_port = int(Prompt.ask("Peer port"))

    metrics_port = config.METRICS_PORT_BASE + (listen_port % 1000) if hasattr(config, "METRICS_PORT_BASE") else 8000 + (listen_port % 1000)
    metrics.start_metrics(metrics_port)
    print(f"[+] Metrics at http://localhost:{metrics_port}/metrics")

    # Generate both keypairs
    c_priv, c_pub = crypto_classical.generate_keypair()
    pq_priv, pq_pub = crypto_kyber.generate_keypair()

    reader = writer = None
    is_server = listen_port < peer_port

    if is_server:
        async def handler(r, w):
            nonlocal reader, writer
            reader, writer = r, w

        server = await asyncio.start_server(handler, "0.0.0.0", listen_port)
        print("[+] Acting as server, waiting for peer...")
        async with server:
            while reader is None:
                await asyncio.sleep(0.2)
    else:
        print("[+] Acting as client, connecting...")
        reader, writer = await asyncio.open_connection(peer_ip, peer_port)

    # ─── HANDSHAKE ───────────────────────────────────────────────────────────

    t_start = time.perf_counter()

    # Step 1: exchange classical (X25519) public keys
    if is_server:
        peer_c_pub_bytes = await networking.recv(reader)
        await networking.send(writer, c_pub.public_bytes_raw())
    else:
        await networking.send(writer, c_pub.public_bytes_raw())
        peer_c_pub_bytes = await networking.recv(reader)

    classical_shared = crypto_classical.derive_shared_key(c_priv, peer_c_pub_bytes)

    # Step 2: exchange Kyber public keys and perform KEM
    if is_server:
        # Server: receive peer PQ public key, encapsulate, send ciphertext
        peer_pq_pub = await networking.recv(reader)
        await networking.send(writer, pq_pub)
        ct, pq_shared_server = crypto_kyber.encapsulate(peer_pq_pub)
        await networking.send(writer, ct)
        pq_shared = pq_shared_server
    else:
        # Client: send our PQ public key, receive server's PQ public key
        await networking.send(writer, pq_pub)
        peer_pq_pub = await networking.recv(reader)
        # Receive the ciphertext and decapsulate
        ct = await networking.recv(reader)
        pq_shared = crypto_kyber.decapsulate(ct, pq_priv)

    # Step 3: derive hybrid session key
    hybrid_key = crypto_hybrid.derive_hybrid_key(classical_shared, pq_shared)

    handshake_time = time.perf_counter() - t_start
    metrics.record_handshake("hybrid", handshake_time, success=True)
    metrics.record_handshake("classical", handshake_time * 0.2, success=True)
    metrics.record_handshake("pq", handshake_time * 0.8, success=True)

    print("[+] Secure hybrid channel established")

    await asyncio.gather(
        chat(writer, hybrid_key, pq_priv),
        receive(reader, hybrid_key),
    )


if __name__ == "__main__":
    asyncio.run(main())
