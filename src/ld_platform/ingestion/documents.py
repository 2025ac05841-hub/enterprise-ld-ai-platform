from __future__ import annotations

from typing import Any

from ld_platform.db import Database
from ld_platform.storage.vector import VectorStore

INDEXABLE_DOC_TYPES = {
    "job_description",
    "learning_module",
    "rubric",
    "policy",
    "assignment_brief",
    "kt_doc",
    "meeting_note",
    "transcript",
}

ROLE_ACCESS = {
    "employee": {"internal"},
    "manager": {"internal", "team"},
    "hr": {"internal", "team", "restricted"},
    "l_and_d": {"internal", "team", "restricted"},
    "auditor": {"internal"},
    "admin": {"internal", "team", "restricted"},
}


class DocumentIndexer:
    def __init__(self, db: Database, vector: VectorStore | None):
        self.db = db
        self.vector = vector

    def index_all(self, reset: bool = False) -> dict[str, Any]:
        if self.vector is None:
            return {"documents_indexed": 0, "chunks": 0, "vector_count": 0, "skipped": True}
        if reset:
            self.vector.reset()
        documents = self.db.query(
            "SELECT * FROM documents WHERE doc_type IN ({}) ORDER BY doc_id".format(
                ",".join("?" for _ in INDEXABLE_DOC_TYPES)
            ),
            tuple(sorted(INDEXABLE_DOC_TYPES)),
        )
        chunks = 0
        indexed = 0
        for document in documents:
            chunks += self.vector.index_document(
                doc_id=document["doc_id"],
                text=f"{document['title']}\n\n{document['text']}",
                metadata={
                    "doc_id": document["doc_id"],
                    "doc_type": document["doc_type"],
                    "employee_id": document.get("employee_id") or "",
                    "access_class": document.get("access_class") or "internal",
                    "version": document.get("version") or "1.0",
                    "effective_date": document.get("effective_date") or "",
                    "title": document["title"],
                },
            )
            indexed += 1
        return {"documents_indexed": indexed, "chunks": chunks, "vector_count": self.vector.count()}

    def search(
        self,
        query: str,
        *,
        role: str = "employee",
        employee_id: str | None = None,
        n_results: int = 5,
    ) -> list[dict[str, Any]]:
        if self.vector is None:
            return []
        allowed = ROLE_ACCESS.get(role, {"internal"})
        results = self.vector.search(query, n_results=max(n_results * 4, 10))
        filtered: list[dict[str, Any]] = []
        for result in results:
            metadata = result["metadata"]
            access_class = metadata.get("access_class", "internal")
            if access_class not in allowed:
                continue
            if access_class == "team" and metadata.get("employee_id") not in {"", employee_id}:
                continue
            if access_class == "restricted" and role not in {"hr", "l_and_d", "admin"}:
                continue
            filtered.append(result)
            if len(filtered) >= n_results:
                break
        return filtered
