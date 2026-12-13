"""Offline hashed token vectors. No model download or external service required."""
import hashlib
import os
from functools import lru_cache
import re
import numpy as np

@lru_cache(maxsize=1)
def semantic_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def get_embedding(text: str):
    if os.getenv("CAREERPILOT_SEMANTIC") == "1":
        return semantic_model().encode(text, normalize_embeddings=True)
    vector = np.zeros(4096, dtype=float)
    for token in re.findall(r"[a-z0-9+#.]+", text.lower()):
        index = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=4).digest(), "big") % len(vector)
        vector[index] += 1
    norm = np.linalg.norm(vector)
    return vector / norm if norm else vector

def calculate_semantic_similarity(text1: str, text2: str) -> float:
    return round(float(get_embedding(text1) @ get_embedding(text2)) * 100, 2)
