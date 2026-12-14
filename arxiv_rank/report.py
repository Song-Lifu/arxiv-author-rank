"""CSV and Markdown exports for both ranking modes."""

import csv
import json
from collections import Counter
from datetime import date, timedelta

from .papers import categories
from .stats import analyze


def write(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        for row in rows:
            writer.writerow(
                [
                    json.dumps(v, ensure_ascii=False)
                    if isinstance(v, (list, dict))
                    else v
                    for v in row
                ]
            )


def table(header, rows):
    def line(row):
        return (
            "| "
            + " | ".join(str(x).replace("|", r"\|").replace("\n", " ") for x in row)
            + " |"
        )

    return "\n".join([line(header), line(["---"] * len(header)), *map(line, rows)])


def months(meta):
    a, b = map(date.fromisoformat, (meta["start"], meta["end"]))
    return sorted(
        {(a + timedelta(days=i)).strftime("%Y-%m") for i in range((b - a).days + 1)}
    )


def export(out, index, meta, rows, details, *, institution=False, notes=""):
    out.mkdir(exist_ok=True, parents=True)
    labels = ["Rank", "Author"] + (["Institution"] if institution else [])
    header = labels + [
        "Paper Count",
        "Fractional Count",
        "Single-author Papers",
        "Average Coauthors",
        "Main Categories",
        *months(meta),
        "Identity Status",
    ]
    write(out / "author_ranking.csv", header, rows)
    write(
        out / "top_authors_papers.csv",
        labels
        + [
            "arXiv ID",
            "Title",
            "First Submitted UTC",
            "Authors",
            "Primary Category",
            "All Categories",
            "arXiv URL",
        ]
        + (["Evidence PDF", "Fraction"] if institution else ["Fraction", "Version"]),
        details,
    )
    mc = Counter(p.date.strftime("%Y-%m") for p in index.values())
    cc = Counter(
        c for p in index.values() for c in categories(p, meta["cat"], meta["aliases"])
    )
    names = Counter()
    from .papers import key

    for p in index.values():
        names.update(set(map(key, p.authors)))
    mode = "姓名＋署名机构" if institution else "规范化署名"
    last = max((p.date.isoformat() for p in index.values()), default="—")
    text = f"""# arXiv · {mode}

{meta["start"]} 至 {meta["end"]}，按 UTC 首次提交日，含首尾。分类 {", ".join(meta["cat"])}，扩展别名 {meta["aliases"]}，关键词 {meta["keyword"]}。

共 {len(index):,} 篇，{len(names):,} 个规范化署名。最新命中 {last}。公开索引可能有公告延迟。姓名或姓名与机构组合均无法保证自然人唯一。

{table(header, rows)}

{notes}

## 数据检查

{chr(10).join("- " + s for s in meta["checks"])}

## 全部入选论文

{table(["月份", "篇数"], [(m, mc[m]) for m in months(meta)])}

{table(["分类", "篇数"], sorted(cc.items()))}

{table(["每个署名的发文量", "署名数"], sorted(Counter(names.values()).items()))}
"""
    (out / "summary.md").write_text(text, encoding="utf8")
    print(text.split("## 全部入选论文")[0])


def by_name(out, index, meta, n):
    rows, details, audit, _ = analyze(
        index.values(), meta["cat"], meta["aliases"], months(meta), n
    )
    export(out, index, meta, rows, details)
    write(
        out / "identity_audit.csv",
        [
            "Author",
            "Spellings",
            "Coauthored component sizes",
            "Frequent collaborators",
            "Category counts",
            "Possible variants sharing collaborator",
        ],
        audit,
    )
