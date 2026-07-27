"""
Integration tests for ChatServer WebSocket server.

Starts a real ChatServer on a random port, connects real websockets
clients, and verifies the full message flow.
"""
import asyncio
import json
import pytest
import websockets

from app.server import ChatServer


async def start_test_server():
    """Start a ChatServer on a random available port. Returns (server_obj, port)."""
    # Pick a free port by binding to port 0
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()

    server = ChatServer(host="127.0.0.1", port=port, metrics_port=0)

    # Override start() to skip metrics (port 0 is not valid for prometheus)
    async def _serve():
        async with websockets.serve(server.handle_client, "127.0.0.1", port):
            await asyncio.Future()

    task = asyncio.create_task(_serve())
    await asyncio.sleep(0.05)  # Give server time to start
    return server, port, task


@pytest.mark.asyncio
async def test_register_and_welcome():
    server, port, task = await start_test_server()
    try:
        uri = f"ws://127.0.0.1:{port}"
        async with websockets.connect(uri) as ws:
            await ws.send(json.dumps({"type": "register", "username": "Alice"}))
            raw = await asyncio.wait_for(ws.recv(), timeout=2)
            data = json.loads(raw)
            assert data["type"] == "welcome"
            assert "Alice" in data["message"]
            assert isinstance(data["users"], list)
    finally:
        task.cancel()


@pytest.mark.asyncio
async def test_key_exchange_ack():
    server, port, task = await start_test_server()
    try:
        uri = f"ws://127.0.0.1:{port}"
        async with websockets.connect(uri) as ws:
            await ws.send(json.dumps({"type": "register", "username": "Bob"}))
            await ws.recv()  # welcome

            await ws.send(json.dumps({
                "type": "key_exchange",
                "classical_pub": "aabbccdd" * 8,
                "pq_pub": "ddeeff00" * 8,
            }))
            raw = await asyncio.wait_for(ws.recv(), timeout=2)
            data = json.loads(raw)
            assert data["type"] == "key_exchange_ack"
            assert data["status"] == "success"
    finally:
        task.cancel()


@pytest.mark.asyncio
async def test_broadcast_message_to_second_client():
    server, port, task = await start_test_server()
    try:
        uri = f"ws://127.0.0.1:{port}"
        async with websockets.connect(uri) as ws1, websockets.connect(uri) as ws2:
            # Register both clients
            await ws1.send(json.dumps({"type": "register", "username": "Alice"}))
            await asyncio.wait_for(ws1.recv(), timeout=2)  # welcome

            await ws2.send(json.dumps({"type": "register", "username": "Bob"}))
            await asyncio.wait_for(ws2.recv(), timeout=2)  # welcome
            # ws1 gets user_joined notification for Bob
            await asyncio.wait_for(ws1.recv(), timeout=2)

            # Alice sends a message
            await ws1.send(json.dumps({
                "type": "message",
                "message": "Hello Bob!",
                "encryption_mode": "hybrid",
            }))

            # Bob should receive it
            raw = await asyncio.wait_for(ws2.recv(), timeout=2)
            data = json.loads(raw)
            assert data["type"] == "message"
            assert data["from"] == "Alice"
            assert data["message"] == "Hello Bob!"
            assert data["encryption_mode"] == "hybrid"
    finally:
        task.cancel()


@pytest.mark.asyncio
async def test_user_joined_notification():
    server, port, task = await start_test_server()
    try:
        uri = f"ws://127.0.0.1:{port}"
        async with websockets.connect(uri) as ws1, websockets.connect(uri) as ws2:
            await ws1.send(json.dumps({"type": "register", "username": "Alice"}))
            await asyncio.wait_for(ws1.recv(), timeout=2)

            await ws2.send(json.dumps({"type": "register", "username": "Bob"}))
            await asyncio.wait_for(ws2.recv(), timeout=2)  # Bob's welcome

            # Alice should get user_joined for Bob
            raw = await asyncio.wait_for(ws1.recv(), timeout=2)
            data = json.loads(raw)
            assert data["type"] == "user_joined"
            assert data["username"] == "Bob"
    finally:
        task.cancel()


@pytest.mark.asyncio
async def test_message_history_included_in_welcome():
    server, port, task = await start_test_server()
    try:
        uri = f"ws://127.0.0.1:{port}"
        async with websockets.connect(uri) as ws1:
            await ws1.send(json.dumps({"type": "register", "username": "Alice"}))
            await asyncio.wait_for(ws1.recv(), timeout=2)

            # Alice sends a message
            await ws1.send(json.dumps({
                "type": "message",
                "message": "History test",
                "encryption_mode": "hybrid",
            }))
            await asyncio.sleep(0.05)

        # Second client joins and should see history
        async with websockets.connect(uri) as ws2:
            await ws2.send(json.dumps({"type": "register", "username": "Bob"}))
            raw = await asyncio.wait_for(ws2.recv(), timeout=2)
            data = json.loads(raw)
            assert data["type"] == "welcome"
            assert isinstance(data["history"], list)
    finally:
        task.cancel()
