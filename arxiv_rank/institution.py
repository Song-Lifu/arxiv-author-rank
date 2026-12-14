"""Recompute the name/institution ranking from the reviewed evidence ledger."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction

from .papers import categories, key
from .report import export, months, write
from .stats import group, top


def is_ai(row):
    return (row.get("Review method") or "").strip().lower() == "ai-assisted"


def aggregate(index, ledger):
    pairs = defaultdict(dict)
    reviewed = set()
    unknown = set()
    labels = {}
    for row in ledger:
        if row.get("Status", "checked").strip().lower() != "checked":
            continue
        name, inst = row["Author"], row["Institution"].strip()
        p = index[row["arXiv ID"]]
        person = key(name)
        if person not in map(key, p.authors) or p.version != int(row["Version"]):
            raise ValueError(row)
        if not 1 <= int(row["Evidence version"]) <= p.version:
            raise ValueError(row)
        unit = (person, p.id)
        reviewed.add(unit)
        if not inst:
            unknown.add(unit)
            continue
        pair = (person, key(inst))
        labels[pair] = (name, inst)
        pairs[pair][p.id] = row
    if unknown & {
        (name, pid) for (name, org), papers in pairs.items() for pid in papers
    }:
        raise ValueError("conflicting evidence")
    return pairs, labels, reviewed, unknown


def by_institution(out, index, meta, n, review):
    groups, names = group(index.values())
    with review.open(encoding="utf-8-sig", newline="") as f:
        ledger = list(csv.DictReader(f))
    pairs, labels, reviewed, unknown = aggregate(index, ledger)
    ranking = list(top(pairs, n))
    cutoff = len(pairs[ranking[-1][1]]) if len(ranking) >= n else 1
    required = {(k, p.id) for k, ps in groups.items() if len(ps) >= cutoff for p in ps}
    missing = required - reviewed
    if missing:
        raise ValueError(
            f"{len(missing)} bylines still need review. Run prepare with --top {n} and --review {review}."
        )
    out.mkdir(exist_ok=True, parents=True)
    month_keys = months(meta)
    pending = Counter(k for k, pid in unknown)
    rows, details = [], []
    for rank, pair in ranking:
        name, org = labels[pair]
        ps = sorted((index[i] for i in pairs[pair]), key=lambda p: p.date)
        cc = Counter(c for p in ps for c in categories(p, meta["cat"], meta["aliases"]))
        mc = Counter(p.date.strftime("%Y-%m") for p in ps)
        sizes = [len(p.authors) for p in ps]
        frac = sum(Fraction(1, s) for s in sizes)
        status = (
            "含大模型辅助标注"
            if any(is_ai(row) for row in pairs[pair].values())
            else "按机构表统计"
        )
        if pending[pair[0]]:
            status += f"，同名另有 {pending[pair[0]]} 篇待定"
        rows.append(
            [
                rank,
                name,
                org,
                len(ps),
                f"{float(frac):.6f}",
                sizes.count(1),
                f"{sum(sizes) / len(ps) - 1:.3f}",
                ", ".join(sorted(cc, key=lambda c: (-cc[c], c))[:3]),
                *(mc[m] for m in month_keys),
                status,
            ]
        )
        for p in ps:
            r = pairs[pair][p.id]
            details.append(
                [
                    rank,
                    name,
                    org,
                    p.id,
                    p.title,
                    p.date.isoformat(),
                    list(p.authors),
                    p.primary,
                    list(p.cats),
                    "https://arxiv.org/abs/" + p.id,
                    r["PDF"],
                    str(Fraction(1, len(p.authors))),
                ]
            )
    write(
        out / "all_pairs.csv",
        [
            "Author",
            "Institution",
            "Count",
            "Unassigned same name",
            "Upper bound",
            "IDs",
        ],
        [
            [
                *labels[pair],
                len(v),
                pending[pair[0]],
                len(v) + pending[pair[0]],
                sorted(v),
            ]
            for pair, v in sorted(pairs.items(), key=lambda x: (-len(x[1]), x[0]))
        ],
    )
    write(
        out / "unknown.csv",
        ["Name", "ID", "Title", "PDF"],
        [
            [
                names[k].most_common(1)[0][0],
                i,
                index[i].title,
                "https://arxiv.org/pdf/" + i,
            ]
            for k, i in sorted(unknown)
        ],
    )

    source = "本次统计直接读取机构表，归属准确率未经程序验证。"
    if any(is_ai(row) for row in ledger):
        source += "表中含大模型辅助标注，运行时未调用大模型。请对照原文独立复核。"
    coverage = (
        f"{(len(reviewed) - len(unknown)) / len(reviewed):.2%}"
        if reviewed
        else "无数据"
    )
    notes = f"""**{source}** 机构标注覆盖率为 {coverage}，该比例只反映有多少署名与论文组合填有机构。

标注覆盖 {len(set(k for k, i in reviewed))} 个署名、{len(set(i for k, i in reviewed))} 篇论文。共 {len(reviewed)} 个署名与论文组合，{len(unknown)} 个机构未知，未参与计数。已覆盖所有原始篇数达到 {cutoff} 的署名。同一篇多个机构分别计入各组，不能跨机构相加。

其余同名待定论文可能改变名次。见 unknown.csv 与 all_pairs.csv 的篇数上界。"""
    if len(ranking) >= n:
        notes += f"\n\n## 第 {n} 个位置的入榜边界\n\n按已标注记录为 {cutoff} 篇。"
        risks = []
        for pair, ps in pairs.items():
            possible = len(ps) + pending[pair[0]]
            if len(ps) < cutoff <= possible:
                risks.append(
                    f"{' / '.join(labels[pair])}（已计 {len(ps)}，上界 {possible}）"
                )
        if risks:
            notes += "若未知记录补齐，以下组合可能达到当前边界。\n\n" + "\n".join(
                "- " + r for r in sorted(risks)
            )
        if any(v >= cutoff for v in pending.values()):
            notes += "\n\n部分姓名仅凭未知记录就可能形成新的入榜组合。"
    export(out, index, meta, rows, details, institution=True, notes=notes)
