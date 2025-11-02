# node.py
"""
A node represents a wallet/device. Run multiple nodes (on different ports) to simulate mesh.
Basic commands:
- register (register device to central bank)
- mint (central bank mints a token to a user)
- send (transfer tokens to recipient pubkey, produce spend_proof, broadcast)
- receive (listen on mesh and process incoming spend proofs)
- reconcile (push pending spends to central bank)
"""

import argparse
import json
import time
import requests
from crypto import generate_keypair, sign_message, verify_signature, sha256_hex, random_nonce_hex
from utils import token_to_bytes, token_id
from db import init_db, execute
from mesh_sim import MeshSimulator
from pathlib import Path
import os
import sqlite3
from datetime import datetime
import base64
import hashlib

CENTRAL = "http://127.0.0.1:9000"

class Node:
    def __init__(self, port, peer_ports=[]):
        self.port = port
        self.peer_ports = peer_ports
        self.mesh = MeshSimulator(listen_port=port, peer_ports=peer_ports)
        init_db()
        self._load_or_create_keys()
        self.mesh.on_message(self._on_mesh_message)
        self.mesh.start_listener()

    def _load_or_create_keys(self):
        keys_file = Path(f"node_{self.port}_keys.json")
        if keys_file.exists():
            d = json.loads(keys_file.read_text())
            self.sk = d["sk"]
            self.vk = d["vk"]
            self.fingerprint = d["fingerprint"]
        else:
            sk, vk = generate_keypair()
            # fingerprint: simulated hardware fingerprint
            fp = sha256_hex((vk + random_nonce_hex(8) + str(time.time())).encode())
            d = {"sk": sk, "vk": vk, "fingerprint": fp}
            keys_file.write_text(json.dumps(d))
            self.sk = sk
            self.vk = vk
            self.fingerprint = fp

    def register(self):
        r = requests.post(f"{CENTRAL}/register_device", json={"pub": self.vk, "fingerprint": self.fingerprint})
        print("registered:", r.json())

    def mint(self, amount, recipient_pub):
        # Simulate central bank minting: token signed by central bank (we simulate CB private key here)
        cb_sk_file = Path("central_sk.hex")
        if not cb_sk_file.exists():
            # create central keypair and store
            sk, vk = generate_keypair()
            cb_sk_file.write_text(sk)
            Path("central_vk.hex").write_text(vk)
        cb_sk = cb_sk_file.read_text().strip()
        # token payload
        token = {
            "owner": recipient_pub,
            "amount": amount,
            "nonce": random_nonce_hex(8),
            "issued_at": datetime.utcnow().isoformat()
        }
        tok_bytes = token_to_bytes(token)
        tokid = token_id(token)
        sig = sign_message(cb_sk, tok_bytes)
        token["issuer_sig"] = sig
        token["id"] = tokid
        # store token in local db if this node is recipient
        if recipient_pub == self.vk:
            self._store_token(token)
        print("minted token id:", tokid)
        return token

    def _store_token(self, token):
        execute("INSERT OR REPLACE INTO tokens (id, owner_pub, amount, payload) VALUES (?,?,?,?)",
                (token["id"], token["owner"], token["amount"], json.dumps(token)))

    def _on_mesh_message(self, msg):
        # handle incoming spend_proof or token transfer messages
        typ = msg.get("type")
        if typ == "spend_proof":
            proof = msg.get("proof")
            # store pending spend proofs, and mark consumed locally
            cid = proof.get("consumed_id")
            # record in consumed table
            execute("INSERT OR REPLACE INTO consumed (token_id, proof) VALUES (?,?)", (cid, json.dumps(proof)))
            print(f"[{self.port}] Received spend proof for {cid}")
        elif typ == "token":
            token = msg.get("token")
            # accept token if signature valid and not already consumed locally
            self._accept_token(token)

    def _accept_token(self, token):
        tid = token.get("id")
        # check if already consumed
        rows = execute("SELECT token_id FROM consumed WHERE token_id=?", (tid,))
        if rows:
            print(f"[{self.port}] Reject token {tid}: already consumed locally")
            return False
        # verify issuer signature (in real system we'd fetch issuer vk; here we simulate central vk)
        cb_vk_file = Path("central_vk.hex")
        if cb_vk_file.exists():
            cb_vk = cb_vk_file.read_text().strip()
            sig_ok = verify_signature(cb_vk, token_to_bytes({k: token[k] for k in token if k not in ("issuer_sig","id")}), token.get("issuer_sig"))
            if sig_ok:
                self._store_token(token)
                print(f"[{self.port}] Accepted token {tid}")
                return True
        # fallback: accept if owner equals our vk and signature of previous owner validated (simplified)
        # store anyway for prototype
        self._store_token(token)
        print(f"[{self.port}] Accepted token (fallback) {tid}")
        return True

    def list_tokens(self):
        rows = execute("SELECT id, owner_pub, amount FROM tokens")
        print("Tokens:")
        for r in rows:
            print(r)

    def send(self, amount, recipient_pub):
        # gather tokens to cover amount (simple greedy)
        rows = execute("SELECT id, amount, payload FROM tokens ORDER BY amount DESC")
        selected = []
        total = 0
        for r in rows:
            selected.append(json.loads(r[2]))
            total += r[1]
            if total >= amount:
                break
        if total < amount:
            print("insufficient funds")
            return False
        # construct new output tokens: one to recipient, change to self if any
        nonce = random_nonce_hex(8)
        out_rec = {
            "owner": recipient_pub,
            "amount": amount,
            "nonce": nonce,
            "prev_inputs": [t["id"] for t in selected],
            "created_at": datetime.utcnow().isoformat()
        }
        # sign new token with sender's private key
        out_bytes = token_to_bytes(out_rec)
        sig_rec = sign_message(self.sk, out_bytes)
        out_rec["owner_sig"] = sig_rec
        out_rec["id"] = token_id(out_rec)
        # change token
        change = total - amount
        outputs = [out_rec]
        if change > 0:
            out_change = {
                "owner": self.vk,
                "amount": change,
                "nonce": random_nonce_hex(8),
                "prev_inputs": [t["id"] for t in selected],
                "created_at": datetime.utcnow().isoformat()
            }
            out_change["owner_sig"] = sign_message(self.sk, token_to_bytes(out_change))
            out_change["id"] = token_id(out_change)
            outputs.append(out_change)
        # create spend proofs: for each consumed input, sign a spend statement
        consumed_ids = [t["id"] for t in selected]
        proofs = []
        for cid in consumed_ids:
            statement = f"spend:{cid}:{out_rec['id']}".encode()
            s = sign_message(self.sk, statement)
            proofs.append({
                "consumed_id": cid,
                "spender_pub": self.vk,
                "spender_sig": s,
                "outputs": [o["id"] for o in outputs],
                "timestamp": datetime.utcnow().isoformat()
            })
            # mark consumed locally
            execute("INSERT OR REPLACE INTO consumed (token_id, proof) VALUES (?,?)", (cid, json.dumps(proofs[-1])))
            # remove token from local tokens table
            execute("DELETE FROM tokens WHERE id=?", (cid,))

        # store outputs if one belongs to self
        for o in outputs:
            if o["owner"] == self.vk:
                self._store_token(o)

        # broadcast spend_proofs and token outputs via mesh
        msg = {"type":"spend_proof", "proof": proofs[0]}  # prototyping with first proof
        self.mesh.broadcast(msg)
        # broadcast token to recipient via mesh
        for o in outputs:
            if o["owner"] == recipient_pub:
                self.mesh.broadcast({"type":"token","token": o})
        # store pending spend to be reconciled with central bank later
        execute("INSERT INTO pending_spends (spend_proof) VALUES (?)", (json.dumps(proofs),))
        print("Sent. outputs:", [o["id"] for o in outputs])
        return {"outputs": outputs, "proofs": proofs}

    def show_consumed(self):
        rows = execute("SELECT token_id, proof FROM consumed")
        print("Consumed:")
        for r in rows:
            print(r[0], json.loads(r[1]))

    def reconcile(self):
        rows = execute("SELECT spend_proof FROM pending_spends")
        bundles = []
        for r in rows:
            bundles.append(json.loads(r[0]))
        # flatten consumed ids
        consumed_ids = []
        for b in bundles:
            for p in b:
                consumed_ids.append(p["consumed_id"])
        # send to central bank
        if not consumed_ids:
            print("Nothing to reconcile")
            return
        r = requests.post(f"{CENTRAL}/reconcile", json={"consumed_ids": consumed_ids})
        print("Reconcile response:", r.json())
        # clear pending_spends
        execute("DELETE FROM pending_spends")
        return r.json()

    def list_pending(self):
        rows = execute("SELECT id, spend_proof FROM pending_spends")
        for r in rows:
            print(r)

    def fingerprint_check(self):
        # re-calc or check fingerprint file - we simulate a possible tamper by changing it externally
        keys_file = Path(f"node_{self.port}_keys.json")
        d = json.loads(keys_file.read_text())
        if d["fingerprint"] != self.fingerprint:
            print("Fingerprint mismatch! Possible tamper detected.")
            # send to central bank to revoke
            requests.post(f"{CENTRAL}/revoke", json={"pub": self.vk})
            print("Revocation requested.")
        else:
            print("Fingerprint OK.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--peers", type=str, default="")
    parser.add_argument("cmd", choices=["register","mint","list","send","consumed","reconcile","pending","fingerprint"])
    parser.add_argument("--amount", type=int, default=0)
    parser.add_argument("--to", type=str, default="")
    args = parser.parse_args()
    peers = [int(x) for x in args.peers.split(",")] if args.peers else []
    node = Node(args.port, peers)
    if args.cmd == "register":
        node.register()
    elif args.cmd == "mint":
        node.mint(args.amount, node.vk)
    elif args.cmd == "list":
        node.list_tokens()
    elif args.cmd == "send":
        if not args.to:
            print("specify --to recipient_pub")
        else:
            node.send(args.amount, args.to)
    elif args.cmd == "consumed":
        node.show_consumed()
    elif args.cmd == "reconcile":
        node.reconcile()
    elif args.cmd == "pending":
        node.list_pending()
    elif args.cmd == "fingerprint":
        node.fingerprint_check()
