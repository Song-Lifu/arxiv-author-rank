from collections import Counter, defaultdict
from fractions import Fraction

from .papers import candidates, categories, key


def group(papers):
    groups = defaultdict(list)
    names = defaultdict(Counter)
    for p in papers:
        seen = set()
        for author in p.authors:
            k = key(author)
            if k not in seen:
                groups[k].append(p)
                names[k][author] += 1
                seen.add(k)
    return groups, names


def credit(k, p):
    return Fraction(sum(key(a) == k for a in p.authors), len(p.authors))


def components(k, papers):
    # Paper components linked by a shared coauthor, excluding focal name.
    clusters = []
    for p in papers:
        co = {key(a) for a in p.authors} - {k}
        ids = {p.id}
        keep = []
        for authors, members in clusters:
            if co & authors:
                co |= authors
                ids |= members
            else:
                keep.append((authors, members))
        clusters = keep + [(co, ids)]
    return sorted(clusters, key=lambda x: -len(x[1]))


def top(groups, n):
    previous = None
    for i, k in enumerate(sorted(groups, key=lambda k: (-len(groups[k]), k)), 1):
        if len(groups[k]) != previous:
            if i > n:
                break
            rank, previous = i, len(groups[k])
        yield rank, k


def analyze(papers, patterns, aliases, months, n):
    groups, names = group(papers)
    buckets = defaultdict(list)
    for k in groups:
        buckets[candidates(k)].append(k)
    ranking, details, audit = [], [], []
    for rank, k in top(groups, n):
        ps = sorted(groups[k], key=lambda p: p.date)
        label = names[k].most_common(1)[0][0]
        sizes = [len(p.authors) for p in ps]
        cats = Counter(c for p in ps for c in categories(p, patterns, aliases))
        counts = Counter(p.date.strftime("%Y-%m") for p in ps)
        clusters = components(k, ps)
        collaborators = Counter(key(a) for p in ps for a in p.authors if key(a) != k)
        variants = [
            v
            for v in buckets[candidates(k)]
            if v != k
            and any(key(a) in collaborators for p in groups[v] for a in p.authors)
        ]
        status = (
            "多组合作，待消歧"
            if sum(bool(co) for co, _ in clusters) > 1
            else "署名统计，身份未确认"
        )
        if any(sum(key(a) == k for a in p.authors) > 1 for p in ps):
            status = "同篇重名，待消歧"
        frac = sum(credit(k, p) for p in ps)
        main = sorted(cats, key=lambda c: (-cats[c], c))[:3]
        ranking.append(
            [
                rank,
                label,
                len(ps),
                f"{float(frac):.6f}",
                sizes.count(1),
                f"{sum(sizes) / len(ps) - 1:.3f}",
                ", ".join(main),
                *(counts[m] for m in months),
                status,
            ]
        )
        audit.append(
            [
                label,
                dict(names[k]),
                [len(ids) for co, ids in clusters if co],
                collaborators.most_common(5),
                dict(sorted(cats.items())),
                sorted(variants),
            ]
        )
        for p in ps:
            details.append(
                [
                    rank,
                    label,
                    p.id,
                    p.title,
                    p.date.isoformat(),
                    list(p.authors),
                    p.primary,
                    list(p.cats),
                    "https://arxiv.org/abs/" + p.id,
                    str(credit(k, p)),
                    p.version,
                ]
            )
    return ranking, details, audit, Counter(map(len, groups.values()))
