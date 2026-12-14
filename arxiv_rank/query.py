from .fetch import MATH, boundaries, harvest, query, request
from .papers import ALIASES, insert, matches, parse


def collect(args):
    checks, pages, index = [], [], {}
    extra = [
        code
        for code, alias in ALIASES.items()
        if args.aliases
        and (alias in args.cat or "math.*" in args.cat)
        and code not in args.cat
        and code not in ("stat.TH", "cs.NA")
    ]

    def count(cats):
        q = query(cats, args.start, args.end)
        n, _, file, stamp = request(q, 0, 1, args.cache)
        pages.append(
            dict(
                query=q,
                start=0,
                total=n,
                rows=min(1, n),
                file=file,
                updated=stamp,
                probe=True,
            )
        )
        return n

    tails = set()
    for cats in [args.cat] + ([extra] if extra else []):
        ids = set()
        ends = set()
        for a, b, entries, record in harvest(cats, args.start, args.end, args.cache):
            ends.add(b)
            pages.append(record)
            for entry in entries:
                p = parse(entry)
                if p.id in ids or not matches(p, a, b, cats):
                    raise ValueError(
                        f"duplicate or out-of-scope record {p.id} in {record}"
                    )
                ids.add(p.id)
                insert(index, p)
        before = len(ids)
        tail = set()
        for entries, record in boundaries(cats, args.start, args.end, args.cache, ends):
            pages.append(record)
            for entry in entries:
                p = parse(entry)
                if p.date.date() > args.end:
                    continue
                if not matches(p, args.start, args.end, cats):
                    raise ValueError("invalid boundary " + p.id)
                if p.id not in ids:
                    print("boundary", p.id, p.date)
                    if p.date.date() == args.end:
                        tail.add(p.id)
                    ids.add(p.id)
                    insert(index, p)
        checks.append(f"周分片 {before:,} 条，交界补查新增 {len(ids) - before} 条。")
        tails.update(tail)
        if tail:
            checks.append(
                f"全期 API 上界 23:59 之外另计 {len(tail)} 篇当日尾分钟投稿，下列全期数含此修正。"
            )
        n = count(cats) + len(tail)
        if n != len(ids):
            raise ValueError(f"{cats} weekly {len(ids)} vs global {n}")
        checks.append(
            f"{', '.join(cats)} 分片唯一 ID 共 {n:,} 个，与全期 API 总数一致。逐页起点、条数、首次提交日期、分类和跨页重复检查通过。"
        )
    if extra:
        union = count(args.cat + extra) + len(tails)
        if union != len(index):
            raise ValueError(f"union {union} vs {len(index)}")
        checks.append(f"合并去重后 {union:,} 篇，与全期 OR 查询一致。")
    if args.cat == ["math.*"]:
        n = count(MATH + extra) + len(tails)
        checks.append(
            f"官方 32 个数学分类显式 OR 查询（沿用所选别名策略）返回 {n:,} 条。"
        )
        if n != len(index):
            raise ValueError(f"enumeration mismatch {n} vs {len(index)}")
    return (
        [
            p
            for p in index.values()
            if matches(p, args.start, args.end, args.cat + extra, args.keyword)
        ],
        checks,
        pages,
    )
