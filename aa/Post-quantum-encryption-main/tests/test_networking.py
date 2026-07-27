"""Unit tests for app.networking (length-prefixed message framing)."""
import asyncio
import pytest

from app import networking


async def make_stream_pair():
    """Create an in-process asyncio reader/writer pair using a socket."""
    # Use asyncio.create_connected_pipes if available, otherwise use a local server
    server_reader = server_writer = None

    async def handler(r, w):
        nonlocal server_reader, server_writer
        server_reader, server_writer = r, w

    server = await asyncio.start_server(handler, "127.0.0.1", 0)
    addr = server.sockets[0].getsockname()
    client_reader, client_writer = await asyncio.open_connection(addr[0], addr[1])

    # Wait for server to accept
    for _ in range(50):
        if server_reader is not None:
            break
        await asyncio.sleep(0.01)

    server.close()
    await server.wait_closed()
    return client_reader, client_writer, server_reader, server_writer


@pytest.mark.asyncio
async def test_send_recv_roundtrip():
    client_r, client_w, server_r, server_w = await make_stream_pair()
    payload = b"hello from client"
    await networking.send(client_w, payload)
    received = await networking.recv(server_r)
    assert received == payload
    client_w.close()
    server_w.close()


@pytest.mark.asyncio
async def test_send_recv_large_payload():
    client_r, client_w, server_r, server_w = await make_stream_pair()
    payload = b"X" * 65536
    await networking.send(client_w, payload)
    received = await networking.recv(server_r)
    assert received == payload
    assert len(received) == 65536
    client_w.close()
    server_w.close()


@pytest.mark.asyncio
async def test_send_recv_empty_payload():
    client_r, client_w, server_r, server_w = await make_stream_pair()
    await networking.send(client_w, b"")
    received = await networking.recv(server_r)
    assert received == b""
    client_w.close()
    server_w.close()


@pytest.mark.asyncio
async def test_multiple_sequential_messages():
    client_r, client_w, server_r, server_w = await make_stream_pair()
    messages = [b"first", b"second", b"third"]
    for msg in messages:
        await networking.send(client_w, msg)
    for msg in messages:
        received = await networking.recv(server_r)
        assert received == msg
    client_w.close()
    server_w.close()


@pytest.mark.asyncio
async def test_send_recv_binary_data():
    client_r, client_w, server_r, server_w = await make_stream_pair()
    payload = bytes(range(256))
    await networking.send(client_w, payload)
    received = await networking.recv(server_r)
    assert received == payload
    client_w.close()
    server_w.close()
