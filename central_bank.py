# central_bank.py
"""
Very small central bank simulation that exposes:
- device registration
- accept reconciliation bundles from nodes
- revoke device pubkeys
- keep master ledger of consumed token ids
"""

from flask import Flask, request, jsonify
import json
from pathlib import Path
DATA_PATH = Path(__file__).parent / "central_state.json"

app = Flask(__name__)
if not DATA_PATH.exists():
    DATA_PATH.write_text(json.dumps({"consumed": [], "revoked": [], "device_reg": {}}))

def load():
    return json.loads(DATA_PATH.read_text())

def save(state):
    DATA_PATH.write_text(json.dumps(state, indent=2))

@app.route("/register_device", methods=["POST"])
def register_device():
    state = load()
    payload = request.get_json()
    pub = payload.get("pub")
    fingerprint = payload.get("fingerprint")
    state["device_reg"][pub] = fingerprint
    save(state)
    return jsonify({"status":"ok"})

@app.route("/reconcile", methods=["POST"])
def reconcile():
    state = load()
    bundle = request.get_json()
    consumed = bundle.get("consumed_ids", [])
    conflicts = []
    for cid in consumed:
        if cid in state["consumed"]:
            conflicts.append(cid)
        else:
            state["consumed"].append(cid)
    save(state)
    return jsonify({"status":"ok","conflicts":conflicts})

@app.route("/revoke", methods=["POST"])
def revoke():
    state = load()
    pub = request.json.get("pub")
    if pub not in state["revoked"]:
        state["revoked"].append(pub)
    save(state)
    return jsonify({"status":"ok"})

@app.route("/status", methods=["GET"])
def status():
    return jsonify(load())

if __name__ == "__main__":
    app.run(port=9000)
