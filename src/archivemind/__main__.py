"""Search the sample archive: python -m archivemind "query"
Without a query, measure search on the bundled question set."""

import json
import sys
from importlib.resources import files

from .store import sample_archive


def main() -> None:
    archive = sample_archive()
    if len(sys.argv) > 1:
        for hit in archive.search(" ".join(sys.argv[1:]), k=3):
            print(f"{hit['score']:.3f}  {hit['id']}  {hit['dated']}  {hit['title']}")
        return
    queries = json.loads(files("archivemind").joinpath("data/queries.json").read_text("utf-8"))
    first = [archive.search(q["query"], k=1)[0]["id"] == q["expected"] for q in queries]
    print(f"right document first: {sum(first)} of {len(first)} queries")


if __name__ == "__main__":
    main()
