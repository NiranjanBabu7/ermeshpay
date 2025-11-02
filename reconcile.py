# reconcile.py
# convenience script to push pending spends from multiple nodes to central bank
import subprocess, json, os

# Example: loop ports 8001,8002 -> call node.py reconcile for each
ports = [8001,8002]
for p in ports:
    subprocess.run(["python","node.py","--port",str(p),"reconcile"])
