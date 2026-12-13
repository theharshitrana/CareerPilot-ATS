"""Offline hashed token vectors. No model download or external service required."""
import hashlib
import re
import numpy as np

def get_embedding(text: str):
    vector = np.zeros(4096, dtype=float)
    for token in re.findall(r"[a-z0-9+#.]+", text.lower()):
        index = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=4).digest(), "big") % len(vector)
        vector[index] += 1
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector

def calculate_semantic_similarity(text1: str, text2: str) -> float:
    return round(float(get_embedding(text1) @ get_embedding(text2)) * 100, 2)
