# ArchiveMind

[![tests](https://github.com/AbdulQadeer-55/archivemind/actions/workflows/tests.yml/badge.svg)](https://github.com/AbdulQadeer-55/archivemind/actions/workflows/tests.yml)

Turns scanned documents into a searchable archive in English and Urdu.

Old scans are cleaned of stains and uneven light before Tesseract reads them. Urdu text is then normalised, because the same word is often stored with different Arabic or Urdu letters and would otherwise be missed in search. Dates such as ۱۲ نومبر ۱۹۵۹ are recognised too.

## Quick start

You need Python 3.11 or newer.

```bash
git clone https://github.com/AbdulQadeer-55/archivemind.git
cd archivemind
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m archivemind "گندم"
```

```text
0.464  fasal  1967-04-20  گندم کی فصل
0.019  kutub-khana  1963-01-05  کتب خانے کا اعلان
0.009  mushaira  1959-11-12  شہر میں مشاعرہ
```

Run it without a query to test search on the bundled samples. The right document comes first for all 7 queries, four in English and three in Urdu. That is a small check on invented documents, not an accuracy claim.

To read scans, install [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) with its Urdu data and run `pip install -e ".[ocr]"`.

## API

```bash
uvicorn archivemind.api:app
```

Open http://127.0.0.1:8000/docs to try it in the browser. A Dockerfile is included.

Add a file with `PUT /documents/{id}` and search with `GET /search?q=...`. Set `ARCHIVE_DB=archive.db` to keep documents after a restart. Text that looks badly read is marked `needs_review`.

## Code

In `src/archivemind/`:

| File | Purpose |
| --- | --- |
| `ocr.py` | Cleans and reads scans |
| `text.py` | Urdu normalisation, dates, language and text quality |
| `store.py` | SQLite storage and FAISS search |
| `data/` | Invented sample documents and queries |

Run the tests with `pytest`.

## Limits

Search matches word forms, not meaning: a query must share word parts with the document. The index is held in memory and suits thousands of documents, not millions. Tesseract reads printed Urdu; expect poor results on handwriting. The API has no login.

## License

[MIT](LICENSE)
