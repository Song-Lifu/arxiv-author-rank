import csv
import hashlib
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from arxiv_rank.__main__ import main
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

    def test_rank_requires_review(self):
        args = ["arxiv-rank", "rank", str(EXAMPLE), "--out", str(self.out)]
        with patch("sys.argv", args), redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as exc:
                main()
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("--review", err.getvalue())
        self.assertFalse(list(self.out.iterdir()))

    def test_fetch_only_saves_snapshot(self):
        args = [
            "arxiv-rank", "fetch", "--cat", "math.*", "--start", "2026-09-01",
            "--end", "2026-12-14", "--out", str(self.out),
        ]
        paper = next(iter(self.index.values()))
        with (
            patch("sys.argv", args),
            patch("arxiv_rank.__main__.collect", return_value=([paper], [], [])),
            redirect_stdout(io.StringIO()),
        ):
            main()
        self.assertEqual(set(load(self.out)[0]), {paper.id})
        self.assertEqual(
            {p.name for p in self.out.iterdir()}, {"snapshot.json", "papers.jsonl.gz"}
        )

    def test_reproduce(self):
        with redirect_stdout(io.StringIO()):
            by_institution(
                self.out, self.index, self.meta, 20, EXAMPLE / "reviewed.csv"
            )
        report = (self.out / "summary.md").read_text(encoding="utf8")
        self.assertIn("大模型辅助标注", report)
        self.assertIn("标注覆盖率为 98.19%", report)
        expected = {
            "author_ranking.csv": "7322d332b704bbf2dd20afa83351d629626701a7551028bc99d51e1732fea972",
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
                r["Institution"] == "香港中文大学"
                and r["Status"] == "checked"
                and r["Review method"] == "ai-assisted"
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

    def test_august_replay_and_cutoff(self):
        folder = EXAMPLE.parent / "math-2026-08"
        index, meta = load(folder)
        with redirect_stdout(io.StringIO()):
            by_institution(self.out, index, meta, 20, folder / "reviewed.csv")
        self.assertEqual(
            (self.out / "author_ranking.csv").read_bytes(),
            (folder / "expected.csv").read_bytes(),
        )
        report = (self.out / "summary.md").read_text(encoding="utf8")
        self.assertIn("Shing-Tung Yau / 清华大学", report)
        with (self.out / "top_authors_papers.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 586)
