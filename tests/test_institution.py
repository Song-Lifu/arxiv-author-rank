from types import SimpleNamespace
from unittest import TestCase

from arxiv_rank.institution import aggregate


class TestInstitution(TestCase):
    def test_split_same_name_and_merge_by_org(self):
        index = {
            i: SimpleNamespace(authors=["Li", "Li"], version=2, id=i) for i in "123"
        }
        rows = [
            {
                "Author": "Li",
                "Institution": org,
                "arXiv ID": i,
                "Version": "2",
                "Evidence version": "1",
            }
            for i, org in [("1", "A"), ("1", "B"), ("1", "A"), ("2", "a"), ("3", "")]
        ]
        pairs, _, checked, unknown = aggregate(index, rows)
        self.assertEqual(set(pairs["li", "a"]), {"1", "2"})
        self.assertEqual(set(pairs["li", "b"]), {"1"})
        self.assertEqual(len(checked), 3)
        self.assertEqual(unknown, {("li", "3")})
