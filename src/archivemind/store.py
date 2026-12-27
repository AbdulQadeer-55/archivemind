"""Keep documents in SQLite and search them with FAISS."""

import json
import sqlite3
import threading
from importlib.resources import files

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .text import find_date, language, normalise, quality

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL,
    language TEXT NOT NULL, dated TEXT, quality REAL NOT NULL
)
"""
COLUMNS = ("id", "title", "body", "language", "dated", "quality")


class Archive:
    def __init__(self, path: str = ":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute(SCHEMA)
        self.lock = threading.RLock()
        self.index = None

    def add(self, doc_id: str, text: str) -> dict:
        body = normalise(text)
        if not body:
            raise ValueError("The document has no text")
        title = body.splitlines()[0][:120]
        row = (doc_id, title, body, language(body), find_date(body), quality(body))
        with self.lock, self.db:
            marks = ", ".join("?" * len(COLUMNS))
            self.db.execute(f"INSERT OR REPLACE INTO documents VALUES ({marks})", row)
            self.index = None
        return dict(zip(COLUMNS, row, strict=True))

    def _build(self) -> None:
        rows = self.db.execute("SELECT id, title, body FROM documents ORDER BY id").fetchall()
        self.ids = [r[0] for r in rows]
        # Character fragments match related Urdu and English word forms
        # without a stemmer, and survive small OCR mistakes.
        self.vectorizer = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, max_features=60_000
        )
        vectors = self.vectorizer.fit_transform([f"{t} {b}" for _, t, b in rows])
        dense = vectors.toarray().astype(np.float32)
        self.index = faiss.IndexFlatIP(dense.shape[1])
        self.index.add(dense)

    def search(self, query: str, k: int = 5, lang: str | None = None) -> list[dict]:
        with self.lock:
            if not self.db.execute("SELECT 1 FROM documents LIMIT 1").fetchone():
                return []
            if self.index is None:
                self._build()
            vector = self.vectorizer.transform([normalise(query)]).toarray().astype(np.float32)
            scores, order = self.index.search(vector, len(self.ids))
            results = []
            for score, i in zip(scores[0], order[0], strict=True):
                if score <= 0 or len(results) == k:
                    break
                sql = "SELECT * FROM documents WHERE id = ?"
                row = self.db.execute(sql, (self.ids[i],)).fetchone()
                doc = dict(zip(COLUMNS, row, strict=True))
                if lang in (None, doc["language"]):
                    results.append(doc | {"score": round(float(score), 3)})
            return results


def sample_archive() -> Archive:
    archive = Archive()
    for item in json.loads(files("archivemind").joinpath("data/samples.json").read_text("utf-8")):
        archive.add(item["id"], item["text"])
    return archive
