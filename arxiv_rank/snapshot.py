"""Portable snapshot of public bibliographic facts, excluding abstracts."""

import gzip
import hashlib
import json
from datetime import datetime

from .papers import Paper, insert


def save(folder, papers, meta):
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "papers.jsonl.gz"
    tmp = path.with_suffix(".tmp")
    with (
        tmp.open("wb") as f,
        gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0) as z,
    ):
        for p in papers:
            row = [
                p.id,
                p.version,
                p.date.isoformat(),
                p.title,
                p.authors,
                p.primary,
                p.cats,
            ]
            z.write((json.dumps(row, ensure_ascii=False) + "\n").encode())
    tmp.replace(path)
    with path.open("rb") as f:
        meta.update(
            count=len(papers), sha256=hashlib.file_digest(f, "sha256").hexdigest()
        )
    (folder / "snapshot.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf8"
    )


def load(folder):
    meta = json.loads((folder / "snapshot.json").read_text(encoding="utf8"))
    path = folder / "papers.jsonl.gz"
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != meta["sha256"]:
            raise ValueError("snapshot checksum mismatch")
    index = {}
    with gzip.open(path, "rt", encoding="utf8") as f:
        for line in f:
            pid, v, date, title, authors, primary, cats = json.loads(line)
            insert(
                index,
                Paper(
                    pid,
                    v,
                    title,
                    "",
                    datetime.fromisoformat(date),
                    tuple(authors),
                    primary,
                    tuple(cats),
                ),
            )
    if len(index) != meta["count"]:
        raise ValueError("snapshot count mismatch")
    return index, meta
