import csv
import io
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import UTC, date, datetime
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from arxiv_rank.institution import by_institution
from arxiv_rank.papers import Paper, categories, insert, key, matches
from arxiv_rank.report import write
from arxiv_rank.stats import group, top


class TestRank(unittest.TestCase):
    p = Paper(
        "2609.00100",
        1,
        "A proof",
        "Complex Analysis",
        datetime(2026, 9, 1, tzinfo=UTC),
        ("Éva Li", "B", "C"),
        "cs.LG",
        ("cs.LG", "math.AP", "math.DG"),
    )
    start, end = date(2026, 9, 1), date(2026, 12, 14)

    def test_versions(self):
        index = {}
        for v in (1, 3, 2, 3):
            insert(index, replace(self.p, version=v))
        self.assertEqual([x.version for x in index.values()], [3])

    def test_dates(self):
        for ts, expected in [
            ("2026-08-31T23:59:59Z", False),
            ("2026-09-01T00:00:00Z", True),
            ("2026-12-14T23:59:59Z", True),
            ("2026-12-15T00:00:00Z", False),
        ]:
            p = replace(self.p, date=datetime.fromisoformat(ts))
            self.assertEqual(
                matches(p, self.start, self.end, ["math.*"], ["PROOF", "complex"]),
                expected,
            )
        self.assertFalse(matches(self.p, self.start, self.end, ["math.*"], ["absent"]))

    def test_counts(self):
        ps = [self.p, replace(self.p, id="2", authors=("E\u0301VA  li",))]
        meta = dict(
            start="2026-09-01", end="2026-09-30", cat=["math.*"],
            aliases=False, keyword=[], checks=[],
        )
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            out = Path(tmp)
            review = out / "review.csv"
            write(
                review,
                ["Author", "Institution", "arXiv ID", "Version", "Evidence version", "PDF"],
                [[a, "University A", p.id, 1, 1, ""] for p in ps for a in p.authors],
            )
            by_institution(out, {p.id: p for p in ps}, meta, 2, review)
            with (out / "author_ranking.csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))[1:]
            with (out / "top_authors_papers.csv").open(encoding="utf-8-sig") as f:
                details = list(csv.DictReader(f))
        self.assertEqual(
            rows[0][2:9],
            ["University A", "2", "1.333333", "1", "1.000", "math.AP, math.DG", "2"],
        )
        self.assertEqual([r[0] for r in rows], ["1", "2", "2"])
        self.assertEqual(len(details), 4)
        shares = [Fraction(r["Fraction"]) for r in details if r["arXiv ID"] == self.p.id]
        self.assertEqual(shares, [Fraction(1, 3)] * 3)

    def test_identity(self):
        self.assertNotEqual(key("Éva Li"), key("Eva Li"))
        self.assertNotEqual(key("E. Li"), key("Eva Li"))
        p = replace(self.p, authors=("A", "a", "C"))
        self.assertEqual(len(group([p])[0]["a"]), 1)

    def test_alias(self):
        p = replace(self.p, cats=("cs.IT", "math-ph"))
        self.assertEqual(categories(p, ["math.*"], True), {"math.IT", "math.MP"})
        self.assertFalse(categories(p, ["math.*"], False))

    def test_cutoff(self):
        result = list(top({"a": [1, 2], "b": [1, 2], "c": [1]}, 1))
        self.assertEqual(result, [(1, "a"), (1, "b")])

    def test_boundary_and_incomplete_snapshot(self):
        from argparse import Namespace
        from pathlib import Path
        from unittest.mock import patch

        from arxiv_rank.query import collect

        late = replace(
            self.p, id="late", date=datetime.fromisoformat("2026-09-07T23:59:47Z")
        )
        args = Namespace(
            start=self.start,
            end=self.end,
            cat=["math.*"],
            aliases=False,
            keyword=[],
            cache=Path("cache"),
        )
        with (
            patch("arxiv_rank.query.parse", side_effect=lambda p: p),
            patch(
                "arxiv_rank.query.harvest",
                return_value=[(self.start, self.end, [self.p], {})],
            ),
            patch("arxiv_rank.query.request", return_value=(2, [], "test", "now")),
            patch("arxiv_rank.query.boundaries", return_value=[([late], {})]) as seams,
        ):
            papers, _, _ = collect(args)
            self.assertEqual({p.id for p in papers}, {self.p.id, "late"})
            seams.return_value = []
            with self.assertRaisesRegex(ValueError, "weekly"):
                collect(args)
