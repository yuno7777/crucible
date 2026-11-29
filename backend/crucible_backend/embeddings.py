"""Deterministic 384-dimensional failure text embeddings for pgvector cosine clustering."""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache

import numpy as np

from crucible_backend.config import settings

EMBEDDING_DIM = 384
_TOKEN_RE = re.compile(r"[a-z0-9_#-]+")


@lru_cache(maxsize=1)
def _load_hf_model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def _deterministic_ngram_embedding(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Hash word unigrams, bigrams, and character trigrams into a unit-norm 384-dim vector."""
    normalized = text.lower().strip()
    if not normalized:
        vec = np.zeros(dim, dtype=np.float64)
        vec[0] = 1.0
        return vec.tolist()

    tokens = _TOKEN_RE.findall(normalized)
    features: list[tuple[str, float]] = []

    # Word unigrams carry strong semantic weight
    for tok in tokens:
        features.append((f"w:{tok}", 2.0))

    # Word bigrams capture multi-word root cause signatures
    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i + 1]}", 1.5))

    # Character 4-grams provide morphological robustness
    compact = " ".join(tokens)
    if len(compact) >= 4:
        for i in range(len(compact) - 3):
            features.append((f"c:{compact[i : i + 4]}", 0.5))

    vec = np.zeros(dim, dtype=np.float64)
    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        idx = val % dim
        sign = 1.0 if ((val >> 16) & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = float(np.linalg.norm(vec))
    if norm > 0.0:
        vec /= norm
    else:
        vec[0] = 1.0

    return [round(float(x), 6) for x in vec]


def embed_failure_text(text: str) -> list[float]:
    """Compute a 384-dim L2-normalized embedding for a failure summary."""
    if settings.crucible_embedding_backend.lower() == "hf":
        model = _load_hf_model()
        arr = np.asarray(model.encode(text, normalize_embeddings=True), dtype=np.float64)
        return [round(float(x), 6) for x in arr[:EMBEDDING_DIM]]
    return _deterministic_ngram_embedding(text)
