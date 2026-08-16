import json
from pathlib import Path
from typing import Iterator

from app.rag.models import Document


def load_documents(path: Path) -> Iterator[Document]:
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            yield Document(
                doc_id=row["doc_id"],
                source_type=row["source_type"],
                title=row.get("title") or "",
                content=row.get("content") or "",
                selection_type=row.get("selection_type", "related"),
                relevance_score=row.get("relevance_score"),
            )
