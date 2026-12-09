"""Persistent vector store on disk, backed by ChromaDB."""
from collections import Counter

import chromadb
from chromadb.config import Settings

import config


class VectorStore:
    def __init__(self, path=config.DB_DIR, name=config.COLLECTION):
        self.name = name
        self.client = chromadb.PersistentClient(
            path=str(path), settings=Settings(anonymized_telemetry=False)
        )
        self.col = self._collection()

    def _collection(self):
        return self.client.get_or_create_collection(self.name, metadata={"hnsw:space": "cosine"})

    def count(self) -> int:
        return self.col.count()

    def indexed_hash(self, source: str) -> str | None:
        res = self.col.get(where={"source": source}, limit=1, include=["metadatas"])
        return res["metadatas"][0].get("file_hash") if res["metadatas"] else None

    def delete_source(self, source: str) -> None:
        self.col.delete(where={"source": source})

    def add(self, ids, documents, embeddings, metadatas, batch: int = 1000) -> None:
        for i in range(0, len(ids), batch):
            self.col.add(
                ids=ids[i : i + batch],
                documents=documents[i : i + batch],
                embeddings=embeddings[i : i + batch],
                metadatas=metadatas[i : i + batch],
            )

    def query(self, embedding: list[float], k: int = config.TOP_K) -> list[dict]:
        if self.count() == 0:
            return []
        res = self.col.query(
            query_embeddings=[embedding],
            n_results=min(k, self.count()),
            include=["documents", "metadatas", "distances"],
        )
        return [
            {"text": doc, "meta": meta, "score": round(1 - dist, 3)}
            for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
        ]

    def sources(self) -> dict[str, int]:
        """{source_path: number_of_chunks}"""
        metas = self.col.get(include=["metadatas"])["metadatas"]
        return dict(Counter(m["source"] for m in metas))

    def reset(self) -> None:
        self.client.delete_collection(self.name)
        self.col = self._collection()
