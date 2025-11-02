# e₹ MeshPay — Prototype

This repo contains a research-prototype for an offline CBDC system (e₹ MeshPay).

## Run central bank (simulator)
cd backend
pip install -r requirements.txt
python central_bank.py

## Run two nodes
Open two terminals.

Terminal A:
python node.py --port 8001 --peers 8002 register

Terminal B:
python node.py --port 8002 --peers 8001 register

## Mint money to node1 (simulates central bank mint)
python node.py --port 8001 mint --amount 100

## Send from node1 to node2
- obtain node2's public key from node_8002_keys.json file
python node.py --port 8001 send --amount 30 --to <node2_pubkey>

## Reconcile (when online)
python node.py --port 8001 reconcile

## Frontend
cd frontend
npm install
npm start
