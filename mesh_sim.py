# mesh_sim.py
"""
Simple mesh simulator using TCP localhost ports.
Each node runs on a port and can broadcast spend_proofs to peers by connecting to their ports.
This simulates Bluetooth/NFC mesh propagation in a testable way.
"""

import socket
import threading
import json
import time

class MeshSimulator:
    def __init__(self, listen_port, peer_ports):
        self.listen_port = listen_port
        self.peer_ports = set(peer_ports)
        self.handlers = []
        self._running = False

    def start_listener(self):
        self._running = True
        t = threading.Thread(target=self._listener, daemon=True)
        t.start()

    def stop(self):
        self._running = False

    def _listener(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('127.0.0.1', self.listen_port))
        s.listen(5)
        s.settimeout(1.0)
        while self._running:
            try:
                conn, addr = s.accept()
                data = conn.recv(65536)
                try:
                    msg = json.loads(data.decode())
                    for h in self.handlers:
                        h(msg)
                except Exception:
                    pass
                conn.close()
            except Exception:
                time.sleep(0.1)
        s.close()

    def on_message(self, handler):
        self.handlers.append(handler)

    def broadcast(self, msg):
        payload = json.dumps(msg).encode()
        for p in list(self.peer_ports):
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(0.7)
                s.connect(('127.0.0.1', p))
                s.send(payload)
                s.close()
            except Exception:
                # peer unreachable
                pass
