"""
Multi-user chat server with WebSocket support.
Handles encryption key exchange and message routing.
"""
import asyncio
import json
import websockets
from datetime import datetime

from app import config, crypto_classical, crypto_kyber, crypto_hybrid, metrics


class ChatServer:
    """
    Async WebSocket chat server supporting multiple concurrent users.

    Manages client connections, key exchange storage, message routing,
    and Prometheus metrics emission.
    """

    def __init__(
        self,
        host: str = config.DEFAULT_HOST,
        port: int = config.DEFAULT_PORT,
        metrics_port: int = config.DEFAULT_METRICS_PORT,
    ):
        self.host = host
        self.port = port
        self.metrics_port = metrics_port

        # Connected clients: {websocket: user_info}
        self.clients: dict = {}

        # User public keys: {username: {classical_pub, pq_pub}}
        self.user_keys: dict = {}

        # Message history (capped at MAX_HISTORY)
        self.message_history: list = []

    async def register(self, websocket, username: str) -> None:
        """Register a new client connection."""
        self.clients[websocket] = {
            "username": username,
            "connected_at": datetime.now().isoformat(),
        }
        metrics.active_connections.set(len(self.clients))
        metrics.total_users.set(len(self.clients))
        print(f"[+] {username} connected. Total users: {len(self.clients)}")

    async def unregister(self, websocket) -> None:
        """Unregister a client connection and notify peers."""
        if websocket in self.clients:
            username = self.clients[websocket]["username"]
            del self.clients[websocket]
            self.user_keys.pop(username, None)

            metrics.active_connections.set(len(self.clients))
            metrics.total_users.set(len(self.clients))

            print(f"[-] {username} disconnected. Total users: {len(self.clients)}")

            await self.broadcast(
                {
                    "type": "user_left",
                    "username": username,
                    "timestamp": datetime.now().isoformat(),
                }
            )

    async def broadcast(self, message: dict, exclude=None) -> None:
        """Broadcast a message dict to all connected clients."""
        if not self.clients:
            return
        message_json = json.dumps(message)
        tasks = [
            client.send(message_json)
            for client in self.clients
            if client != exclude
        ]
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def handle_client(self, websocket) -> None:
        """Handle a single client connection lifecycle."""
        username = None
        try:
            async for raw in websocket:
                data = json.loads(raw)
                msg_type = data.get("type")

                if msg_type == "register":
                    username = data["username"]
                    await self.register(websocket, username)
                    await websocket.send(
                        json.dumps(
                            {
                                "type": "welcome",
                                "message": f"Welcome to PCQ Messenger, {username}!",
                                "users": [
                                    info["username"]
                                    for info in self.clients.values()
                                ],
                                "history": self.message_history[-50:],
                            }
                        )
                    )
                    await self.broadcast(
                        {
                            "type": "user_joined",
                            "username": username,
                            "timestamp": datetime.now().isoformat(),
                        },
                        exclude=websocket,
                    )

                elif msg_type == "key_exchange":
                    self.user_keys[username] = {
                        "classical_pub": data["classical_pub"],
                        "pq_pub": data["pq_pub"],
                    }
                    await websocket.send(
                        json.dumps({"type": "key_exchange_ack", "status": "success"})
                    )

                elif msg_type == "message":
                    msg_data = {
                        "type": "message",
                        "from": username,
                        "message": data["message"],
                        "encryption_mode": data.get("encryption_mode", "hybrid"),
                        "timestamp": datetime.now().isoformat(),
                    }
                    self.message_history.append(msg_data)
                    if len(self.message_history) > config.MAX_HISTORY:
                        self.message_history.pop(0)
                    await self.broadcast(msg_data, exclude=websocket)
                    metrics.record_message_sent(msg_data["encryption_mode"])

                elif msg_type == "get_user_keys":
                    target = data["username"]
                    if target in self.user_keys:
                        await websocket.send(
                            json.dumps(
                                {
                                    "type": "user_keys",
                                    "username": target,
                                    "keys": self.user_keys[target],
                                }
                            )
                        )

        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            print(f"[!] Error handling client {username}: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if websocket in self.clients:
                await self.unregister(websocket)

    async def start(self) -> None:
        """Start the WebSocket server and Prometheus metrics server."""
        metrics.start_metrics(self.metrics_port)
        print(f"[+] Metrics server started on port {self.metrics_port}")

        metrics.set_security_level("classical", crypto_classical.get_security_level())
        metrics.set_security_level("pq", crypto_kyber.get_security_level())
        metrics.set_security_level("hybrid", crypto_hybrid.get_security_level())

        kyber_sizes = crypto_kyber.get_key_sizes()
        metrics.set_key_sizes(
            "pq",
            public=kyber_sizes["public_key"],
            private=kyber_sizes["private_key"],
            ciphertext=kyber_sizes["ciphertext"],
        )
        metrics.set_key_sizes("classical", public=32, private=32, ciphertext=0)

        print(f"[+] Starting chat server on {self.host}:{self.port}")
        async with websockets.serve(self.handle_client, self.host, self.port):
            await asyncio.Future()  # run forever


def main() -> None:
    """Entry point for the chat server."""
    import argparse

    parser = argparse.ArgumentParser(description="PCQ Messenger Server")
    parser.add_argument("--host", default=config.DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=config.DEFAULT_PORT)
    parser.add_argument(
        "--metrics-port", type=int, default=config.DEFAULT_METRICS_PORT
    )
    args = parser.parse_args()

    server = ChatServer(args.host, args.port, args.metrics_port)
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        print("\n[!] Server stopped by user")


if __name__ == "__main__":
    main()
