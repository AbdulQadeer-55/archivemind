import json
from importlib.resources import files

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from archivemind.api import app
from archivemind.ocr import clean_scan
from archivemind.store import Archive, sample_archive
from archivemind.text import find_date, language, normalise, quality

QUERIES = json.loads(files("archivemind").joinpath("data/queries.json").read_text("utf-8"))


def test_arabic_letters_become_urdu_letters():
    assert normalise("كتاب") == normalise("کتاب")
    assert normalise("کِتَاب\u200c") == "کتاب"
    assert normalise("۱۹۵۹") == "1959"


def test_dates_and_language():
    assert find_date(normalise("۱۲ نومبر ۱۹۵۹")) == "1959-11-12"
    assert find_date("14 March 1952") == "1952-03-14"
    assert find_date("31 February 1952") is None
    assert language("کتب خانہ") == "urdu"
    assert language("library") == "english"


def test_quality_drops_for_garbled_text():
    assert quality("the reading room is open") == 1
    assert quality("th3 r~ad!ng r%%m |s 0p3n") < 0.5


@pytest.mark.parametrize("case", QUERIES, ids=lambda c: c["expected"])
def test_search_finds_the_right_document(case):
    assert sample_archive().search(case["query"], k=1)[0]["id"] == case["expected"]


def test_language_filter_and_replacement(tmp_path):
    path = str(tmp_path / "a.db")
    archive = Archive(path)
    archive.add("a", "An old map of the river")
    archive.add("a", "A new map of the harbour")
    assert archive.search("map", lang="urdu") == []
    archive.db.close()
    assert [h["title"] for h in Archive(path).search("map")] == ["A new map of the harbour"]


def test_stained_page_is_flattened():
    shade = np.linspace(110, 240, 900).astype(np.uint8)
    page = np.tile(shade, (400, 1))
    cv2.putText(page, "Reading Room 1952", (60, 200), cv2.FONT_HERSHEY_SIMPLEX, 2, 20, 4)
    clean = clean_scan(cv2.imencode(".png", page)[1].tobytes())
    assert (clean[300:] == 255).mean() > 0.99
    assert (clean[140:210] == 0).any()


def test_api():
    client = TestClient(app)
    file = {"file": ("n.txt", b"Garden notes\n2 June 1970\nRoses were planted.")}
    added = client.put("/documents/garden", files=file).json()
    assert added["dated"] == "1970-06-02" and not added["needs_review"]
    assert client.get("/search", params={"q": "roses"}).json()[0]["id"] == "garden"
    bad = client.put("/documents/x", files={"file": ("x.png", b"nope")})
    assert bad.status_code == 422
