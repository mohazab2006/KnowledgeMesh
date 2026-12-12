from __future__ import annotations

import math
import re

from app.schemas.search import RetrievedChunkOut

_VEC_RE = re.compile(r"^\s*\[(.*)\]\s*$", re.DOTALL)


def parse_pgvector_text(raw: str) -> list[float]:
    """Parse PostgreSQL vector::text like '[0.1,0.2,...]'."""
    s = raw.strip()
    m = _VEC_RE.match(s)
    if not m:
        raise ValueError("invalid vector text")
    inner = m.group(1).strip()
    if not inner:
        return []
    parts = [p.strip() for p in inner.split(",")]
    return [float(p) for p in parts]


def cosine_sim(a: list[float], b: list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na < 1e-12 or nb < 1e-12:
        return 0.0
    return dot / (na * nb)


def mmr_select(
    query_vec: list[float],
    rows: list[tuple[RetrievedChunkOut, list[float]]],
    top_k: int,
    lambda_mult: float,
) -> list[RetrievedChunkOut]:
    """Maximal Marginal Relevance over embedding vectors."""
    if top_k <= 0 or not rows:
        return []
    lam = min(1.0, max(0.0, lambda_mult))
    remaining = list(range(len(rows)))
    relevance = [cosine_sim(query_vec, emb) for _, emb in rows]
    redundancy = [0.0] * len(rows)
    selected: list[RetrievedChunkOut] = []

    while len(selected) < top_k and remaining:
        best = max(
            remaining,
            key=lambda i: lam * relevance[i] - (1.0 - lam) * redundancy[i],
        )
        remaining.remove(best)
        chunk, embedding = rows[best]
        selected.append(chunk)
        if len(selected) == top_k:
            break
        if lam == 1.0:
            continue

        # Only the newest selection can raise the running maximum. The first
        # similarity replaces the initial zero because it may be negative.
        for i in remaining:
            similarity = cosine_sim(rows[i][1], embedding)
            if len(selected) == 1 or similarity > redundancy[i]:
                redundancy[i] = similarity
    return selected
