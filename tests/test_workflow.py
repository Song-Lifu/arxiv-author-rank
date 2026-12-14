import csv
import hashlib
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from arxiv_rank.institution import by_institution
from arxiv_rank.review import prepare
from arxiv_rank.snapshot import load, save

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "math-2026"


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index, cls.meta = load(EXAMPLE)

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)

    def test_reproduce(self):
        with redirect_stdout(io.StringIO()):
            by_institution(
                self.out, self.index, self.meta, 20, EXAMPLE / "reviewed.csv"
            )
        expected = {
            "author_ranking.csv": "2127ce5a5e24b3ac7051440957b47353f258f87bf3cbbf539b666c521553b1be",
            "top_authors_papers.csv": "d981f491a71e541282ac43ed842b7982ecdf7a659b7e0daed3be09de2c00842b",
        }
        for name, digest in expected.items():
            self.assertEqual(
                hashlib.sha256((self.out / name).read_bytes()).hexdigest(), digest
            )

    def test_reuse_subset(self):
        subset = {"2609.04675": self.index["2609.04675"]}
        with redirect_stdout(io.StringIO()):
            prepare(subset, self.out, 1, EXAMPLE / "reviewed.csv")
        with (self.out / "review.csv").open(encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertTrue(
            any(
                r["Institution"] == "香港中文大学" and r["Status"] == "checked"
                for r in rows
            )
        )
        self.assertTrue(any(r["Status"] == "pending" for r in rows))
        with self.assertRaisesRegex(ValueError, "still need review"):
            by_institution(self.out, subset, self.meta, 1, self.out / "review.csv")
        self.assertFalse((self.out / "author_ranking.csv").exists())

    def test_corrupt_snapshot(self):
        save(self.out, [next(iter(self.index.values()))], dict(self.meta))
        (self.out / "papers.jsonl.gz").write_bytes(b"incomplete")
        with self.assertRaisesRegex(ValueError, "checksum"):
            load(self.out)
