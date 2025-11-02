# backend/crypto.py
import hashlib

class Crypto:
    """Simulate signing offline transactions"""
    def sign_transaction(self, sender, receiver, amount, timestamp):
        data = f"{sender}:{receiver}:{amount}:{timestamp}"
        return hashlib.sha256(data.encode()).hexdigest()

