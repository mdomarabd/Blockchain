import hashlib
import json
import os
import time
from typing import Any

from config import DIFFICULTY

class Blockchain:
    """A small educational proof-of-work blockchain persisted as JSON."""

    def __init__(self, node_name: str, storage_path: str):
        self.node_name = node_name
        self.storage_path = storage_path
        self.chain = []
        self.load_or_create()

    @staticmethod
    def calculate_hash(block: dict) -> str:
        payload = {k: v for k, v in block.items() if k != "hash"}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    def create_genesis(self):
        block = {
            "index": 0,
            "timestamp": time.time(),
            "transactions": [],
            "proof": 0,
            "previous_hash": "0" * 64,
            "created_by": self.node_name,
        }
        block["hash"] = self.calculate_hash(block)
        return block

    def load_or_create(self):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                if isinstance(saved, list) and saved and self.is_valid_chain(saved):
                    self.chain = saved
                    return
            except (OSError, json.JSONDecodeError, TypeError):
                pass
        self.chain = [self.create_genesis()]
        self.save()

    def save(self):
        temp = self.storage_path + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(self.chain, f, indent=2)
        os.replace(temp, self.storage_path)

    def proof_is_valid(self, block: dict) -> bool:
        if block["index"] == 0:
            return True
        return block["hash"].startswith("0" * DIFFICULTY)

    def is_valid_chain(self, chain: list) -> bool:
        if not isinstance(chain, list) or not chain:
            return False
        for i, block in enumerate(chain):
            required = {"index", "timestamp", "transactions", "proof",
                        "previous_hash", "created_by", "hash"}
            if not isinstance(block, dict) or not required.issubset(block):
                return False
            if block["index"] != i:
                return False
            if self.calculate_hash(block) != block["hash"]:
                return False
            if i == 0:
                if block["previous_hash"] != "0" * 64:
                    return False
            else:
                previous = chain[i - 1]
                if block["previous_hash"] != previous["hash"]:
                    return False
                if not block["hash"].startswith("0" * DIFFICULTY):
                    return False
        return True

    def mine_block(self, transactions: list) -> dict:
        previous = self.chain[-1]
        block = {
            "index": len(self.chain),
            "timestamp": time.time(),
            "transactions": transactions,
            "proof": 0,
            "previous_hash": previous["hash"],
            "created_by": self.node_name,
        }
        while True:
            block["hash"] = self.calculate_hash(block)
            if block["hash"].startswith("0" * DIFFICULTY):
                break
            block["proof"] += 1
        self.chain.append(block)
        self.save()
        return block

    def replace_chain(self, candidate: list) -> bool:
        # Longest valid chain wins. Equal-length chains are not replaced.
        if len(candidate) > len(self.chain) and self.is_valid_chain(candidate):
            self.chain = candidate
            self.save()
            return True
        return False

    def tamper_for_demo(self, block_index: int):
        if block_index <= 0 or block_index >= len(self.chain):
            raise ValueError("Choose a non-genesis block index.")
        self.chain[block_index]["transactions"][0]["demo_tampered"] = True
        self.save()

    def restore_from_peers(self, peer_chains: list):
        changed = False
        for candidate in peer_chains:
            if self.replace_chain(candidate):
                changed = True
        return changed
