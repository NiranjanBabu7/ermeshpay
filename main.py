# backend/main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from wallet import Wallet
from mesh_network import MeshNetwork
from typing import Optional

# Initialize app
app = FastAPI(title="e₹ MeshPay")

# Enable CORS so frontend can communicate
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to ["http://localhost:1234"] for stricter control
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize wallet and mesh network
wallet = Wallet()
mesh = MeshNetwork()

# Pydantic model for user creation
class UserCreate(BaseModel):
    username: str
    initial_balance: float = 1000.0

# Pydantic model for transactions
class Transaction(BaseModel):
    sender: str
    receiver: str
    amount: float

@app.get("/")
def root():
    return {"message": "✅ e₹ MeshPay Backend is running!"}

@app.post("/create_user")
def create_user(user: UserCreate):
    """
    Create a new wallet/user.
    """
    try:
        result = wallet.create_user(user.username, user.initial_balance)
        return {
            "status": "success",
            "username": user.username,
            "public_key": result.get("public_key"),
            "private_key": result.get("private_key")
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/balance/{username}")
def balance(username: str):
    """
    Get the balance of a user.
    """
    try:
        bal = wallet.get_balance(username)
        return {"user": username, "balance": bal}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/transaction")
def transaction(tx: Transaction):
    """
    Make a transaction from sender to receiver.
    """
    try:
        result = wallet.make_transaction(tx.sender, tx.receiver, tx.amount)
        return {"status": "success", "details": result}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/sync")
def sync():
    """
    Sync offline transactions in the mesh network.
    """
    try:
        result = mesh.sync_transactions()
        return {"status": "success", "synced_transactions": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))





