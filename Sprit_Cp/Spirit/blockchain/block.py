import hashlib

class Block:
    def __init__(self, data, prev_hash):
        self.data = data
        self.prev_hash = prev_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        content = str(self.data) + self.prev_hash
        return hashlib.sha256(content.encode()).hexdigest()

    def __str__(self):
        return (
            f"Data: {self.data}\n"
            f"Hash: {self.hash}\n"
            f"Prev Hash: {self.prev_hash}\n"
        )