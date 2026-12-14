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

    def test_review_expands_after_a_split_and_preserves_ties(self):
        from arxiv_rank.review import next_threshold

        groups = {
            k: [SimpleNamespace(id=str(i), version=1) for i in range(n)]
            for k, n in [("a", 5), ("b", 4), ("c", 3), ("d", 3), ("e", 1)]
        }
        self.assertEqual(next_threshold(groups, {}, 2), 4)
        prior = {
            (k, p.id, 1): [{"Institution": ("A" if k == "a" else p.id)}]
            for k in ["a", "b"]
            for p in groups[k]
        }
        # Four different institutions each with one article. More names need review.
        self.assertEqual(next_threshold(groups, prior, 2), 3)
        prior.update({("b", p.id, 1): [{"Institution": "B"}] for p in groups["b"][:3]})
        self.assertEqual(next_threshold(groups, prior, 2), 3)
