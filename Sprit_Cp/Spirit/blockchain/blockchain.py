import os
import json
from blockchain.block import Block


class Blockchain:
    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    def create_genesis_block(self):
        genesis = Block("Genesis Block", "0")
        self.chain.append(genesis)

    def add_block(self, data):
        prev_hash = self.chain[-1].hash
        new_block = Block(data, prev_hash)
        self.chain.append(new_block)

    def is_valid(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]
            if current.prev_hash != previous.hash:
                return False
            if current.hash != current.calculate_hash():
                return False
        return True

    def display_chain(self):
        for i, block in enumerate(self.chain):
            print(f"\nBlock {i}")
            print("Data:", block.data)
            print("Hash:", block.hash)
            print("Prev Hash:", block.prev_hash)
        print(f"\n🔒 Chain valid: {self.is_valid()}")

    def save_to_file(self, filename="logs/blockchain_log.txt"):
        os.makedirs("logs", exist_ok=True)
        with open(filename, "a") as f:
            f.write("=" * 40 + "\n")
            for i, block in enumerate(self.chain):
                f.write(f"Block {i}\n")
                f.write(f"Data: {block.data}\n")
                f.write(f"Hash: {block.hash}\n")
                f.write(f"Prev Hash: {block.prev_hash}\n")
                f.write("-" * 40 + "\n")
        print(f"📝 Log saved to {filename}")
