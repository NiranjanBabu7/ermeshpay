from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization

class Wallet:
    def __init__(self):
        # Store users and balances
        self.users = {}

    def create_user(self, username, initial_balance=1000):
        # Generate EC key pair
        private_key = ec.generate_private_key(ec.SECP256K1())
        public_key = private_key.public_key()

        # Serialize keys to hex strings
        private_bytes = private_key.private_numbers().private_value
        public_bytes = public_key.public_numbers().x  # simple representation

        self.users[username] = {
            "balance": initial_balance,
            "private_key": hex(private_bytes),
            "public_key": hex(public_bytes)
        }

        return self.users[username]

    def get_balance(self, username):
        return self.users.get(username, {}).get("balance", 0)

    def make_transaction(self, sender, receiver, amount):
        # Simple transfer logic
        if self.users[sender]["balance"] >= amount:
            self.users[sender]["balance"] -= amount
            self.users[receiver]["balance"] += amount
            return {"sender": sender, "receiver": receiver, "amount": amount}
        else:
            return {"error": "Insufficient funds"}

