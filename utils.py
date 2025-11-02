# utils.py
import json
from crypto import sha256_hex

def token_to_bytes(token):
    # deterministic serialization
    s = json.dumps(token, sort_keys=True, separators=(',', ':'))
    return s.encode()

def token_id(token):
    # token id is hash of token contents without signatures
    return sha256_hex(token_to_bytes(token))
