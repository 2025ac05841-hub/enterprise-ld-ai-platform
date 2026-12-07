from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

from ld_platform.utils import chunk_text

try:
    import chromadb
except Exception:  # pragma: no cover - fallback is exercised only if chroma is unavailable
    chromadb = None


class HashingEmbedder:
    """Deterministic, local bag-of-token embedding. No API, no model download."""

    def __init__(self, dimensions: int = 384):
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = np.zeros(self.dimensions, dtype=np.float32)
        tokens = re.findall(r"[a-z0-9_+#.-]+", (text or "").lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            weight = 1.0 + min(len(token), 24) / 24.0
            vector[index] += sign * weight
        norm = float(np.linalg.norm(vector))
        if norm > 0:
            vector = vector / norm
        return vector.tolist()

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(text) for text in texts]


class VectorStore:
    def __init__(self, path: Path, collection_name: str = "ld_documents"):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.embedder = HashingEmbedder()
        self.backend = "chromadb"
        if chromadb is None:
            raise RuntimeError("chromadb is not installed")
        self.client = chromadb.PersistentClient(path=str(self.path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def index_document(
        self,
        *,
        doc_id: str,
        text: str,
        metadata: dict[str, Any],
        max_chars: int = 700,
    ) -> int:
        chunks = chunk_text(text, max_chars=max_chars)
        if not chunks:
            return 0
        try:
            self.collection.delete(where={"doc_id": doc_id})
        except Exception:
            pass
        ids = [f"{doc_id}::chunk::{index}" for index in range(len(chunks))]
        metadatas = [{**metadata, "doc_id": doc_id, "chunk_index": index} for index in range(len(chunks))]
        self.collection.add(
            ids=ids,
            documents=chunks,
            embeddings=self.embedder.embed_many(chunks),
            metadatas=metadatas,
        )
        return len(chunks)

    def search(
        self,
        query: str,
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        if self.collection.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self.embedder.embed(query)],
            n_results=min(n_results, self.collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = result.get("ids", [[]])[0]
        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        return [
            {
                "id": ids[index],
                "text": documents[index],
                "metadata": metadatas[index],
                "distance": distances[index],
                "score": max(0.0, 1.0 - float(distances[index])),
            }
            for index in range(len(ids))
        ]

    def count(self) -> int:
        return int(self.collection.count())

    def reset(self) -> None:
        name = self.collection.name
        self.client.delete_collection(name=name)
        self.collection = self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )
