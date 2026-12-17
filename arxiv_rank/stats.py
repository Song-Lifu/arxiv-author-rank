from collections import Counter, defaultdict

from .papers import key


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


def top(groups, n):
    previous = None
    for i, k in enumerate(sorted(groups, key=lambda k: (-len(groups[k]), k)), 1):
        if len(groups[k]) != previous:
            if i > n:
                break
            rank, previous = i, len(groups[k])
        yield rank, k
