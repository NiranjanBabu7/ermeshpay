# backend/db.py
class Database:
    """Simulate offline storage"""
    def __init__(self):
        self.users = {}  # {username: balance}
        self.transactions = []

    def save_user(self, username, balance):
        self.users[username] = balance

    def save_transaction(self, tx):
        self.transactions.append(tx)

    def get_all_transactions(self):
        return self.transactions

