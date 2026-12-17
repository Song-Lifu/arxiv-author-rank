"""Command line interface. All paths are relative to the working directory."""

import re
from argparse import ArgumentParser, ArgumentTypeError
from datetime import date
from pathlib import Path

from .institution import by_institution
from .query import collect
from .review import prepare
from .snapshot import load, save


def positive(s):
    val = int(s)
    if val < 1:
        raise ArgumentTypeError("must be positive")
    return val


def main():
    parser = ArgumentParser(
        prog="arxiv-rank", description="Rank arXiv authors by name and institution"
    )
    commands = parser.add_subparsers(dest="action", required=True)
    fetch = commands.add_parser("fetch", help="Save an arXiv metadata snapshot")
    fetch.add_argument(
        "--cat", nargs="+", required=True, help="OR categories, e.g. cs.CL cs.LG"
    )
    fetch.add_argument("--start", type=date.fromisoformat, required=True)
    fetch.add_argument("--end", type=date.fromisoformat, required=True)
    fetch.add_argument(
        "--keyword",
        action="append",
        default=[],
        help="Repeat for AND across title and abstract",
    )
    fetch.add_argument(
        "--aliases", action="store_true", help="Include cs.IT and math-ph for math.*"
    )
    fetch.add_argument("--cache", type=Path, default=Path("cache"))
    rank = commands.add_parser(
        "rank", help="Rank authors by name and reviewed institution"
    )
    prep = commands.add_parser("prepare", help="Prepare an affiliation review sheet")
    prep.add_argument(
        "--pdf-cache", type=Path, help="Download PDFs and suggest text to inspect"
    )
    selection = prep.add_mutually_exclusive_group(required=True)
    selection.add_argument("--min-count", type=positive)
    selection.add_argument(
        "--top",
        type=positive,
        help="Compute the next review threshold from the candidate pool",
    )
    for p in [rank, prep]:
        p.add_argument("snapshot", type=Path)
        p.add_argument(
            "--review",
            type=Path,
            required=p is rank,
            help="CSV of reviewed name and institution assignments",
        )
    rank.add_argument("--top", type=positive, default=20)
    for p in [rank, fetch, prep]:
        p.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    try:
        if a.action == "fetch":
            if a.end < a.start or not all(
                re.fullmatch(r"[a-zA-Z0-9-]+(?:\.(?:[A-Za-z]+|\*))?", c) for c in a.cat
            ):
                parser.error("Invalid category or date range")
            if (a.out / "snapshot.json").exists():
                parser.error(
                    "Snapshot already exists. Use prepare or choose a fresh --out."
                )
            papers, checks, pages = collect(a)
            meta = dict(
                start=str(a.start),
                end=str(a.end),
                cat=a.cat,
                keyword=a.keyword,
                aliases=a.aliases,
                checks=checks,
                pages=pages,
            )
            save(a.out, papers, meta)
            print(f"Saved {len(papers)} papers to {a.out}. Next, run prepare.")
        else:
            index, meta = load(a.snapshot)
            if a.action == "prepare":
                prepare(index, a.out, a.min_count, a.review, a.pdf_cache, top_n=a.top)
            else:
                by_institution(a.out, index, meta, a.top, a.review)
    except (KeyError, ValueError, OSError) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
