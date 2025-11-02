# backend/mesh_network.py
from db import Database

class MeshNetwork:
    """
    Simulates peer-to-peer mesh network for offline transaction syncing.
    """
    def __init__(self):
        self.db = Database()
        self.peers = []

    def register_peer(self, peer_name):
        if peer_name not in self.peers:
            self.peers.append(peer_name)
        return self.peers

    def sync_transactions(self):
        """
        Sync stored offline transactions across peers.
        """
        txs = self.db.get_all_transactions()
        for tx in txs:
            # Here you could simulate broadcasting to peers
            print(f"Syncing TX {tx['id']} to network")
        return txs
