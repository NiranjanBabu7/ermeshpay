# Backend README
1. Start central bank:
   python central_bank.py
2. Start nodes via separate terminals:
   python node.py --port 8001 --peers 8002 register
   python node.py --port 8002 --peers 8001 register
3. Mint to node1:
   python node.py --port 8001 mint --amount 100
4. Send from node1 to node2:
   python node.py --port 8001 send --amount 30 --to <node2_pubkey>
   (fetch pubkey from node2_keys json file)
5. Reconcile when online:
   python node.py --port 8001 reconcile
