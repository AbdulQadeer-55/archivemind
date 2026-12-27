"""HTTP API. Set ARCHIVE_DB to a file path to keep documents between runs."""

import os
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from .ocr import OcrUnavailable, read_scan
from .store import Archive, sample_archive

MAX_BYTES = 20_000_000
app = FastAPI(title="ArchiveMind", version="0.1.0")


@lru_cache
def archive() -> Archive:
    path = os.getenv("ARCHIVE_DB")
    return Archive(path) if path else sample_archive()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.put("/documents/{doc_id}")
def add(doc_id: str, file: Annotated[UploadFile, File()]) -> dict:
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 20 MB")
    try:
        is_text = (file.filename or "").endswith(".txt")
        text = content.decode("utf-8") if is_text else read_scan(content)
        document = archive().add(doc_id, text)
    except OcrUnavailable as error:
        raise HTTPException(503, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, "The file could not be read or has no text") from error
    return document | {"needs_review": document["quality"] < 0.8}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=2, max_length=300)],
    k: Annotated[int, Query(ge=1, le=50)] = 5,
    language: Literal["urdu", "english", "mixed"] | None = None,
) -> list[dict]:
    return archive().search(q, k, language)
