"""Prepare a reusable human review sheet. Blank pending rows never count as reviewed."""

import csv
import hashlib
import re
from collections import defaultdict

from .collect_pdf import collect
from .papers import key
from .report import write
from .stats import group

FIELDS = [
    "Author",
    "arXiv ID",
    "Version",
    "Evidence version",
    "Institution",
    "PDF",
    "PDF SHA256",
    "Status",
    "Hints",
    "Review method",
]


def next_threshold(groups, prior, n):
    """Start at the raw cutoff. Expand only as far as current evidence requires."""
    sizes = sorted((len(ps) for ps in groups.values()), reverse=True)
    if not sizes:
        return 1
    raw = sizes[min(n, len(sizes)) - 1]
    pairs = defaultdict(set)
    unreviewed = []
    for k, ps in groups.items():
        missing = False
        for p in ps:
            known = prior.get((k, p.id, p.version), [])
            if not known:
                missing = True
            for row in known:
                if org := key(row["Institution"]):
                    pairs[k, org].add(p.id)
        if missing:
            unreviewed.append(len(ps))
    counts = sorted(map(len, pairs.values()), reverse=True)
    floor = counts[n - 1] if len(counts) >= n else 1
    # When institutions split a name, review the next frequency tier before
    # committing to a much larger PDF download at the provisional cutoff.
    return max(floor, min(raw, max(unreviewed, default=1)))


def prepare(index, out, minimum, previous=None, pdfs=None, *, top_n=None):
    out.mkdir(parents=True, exist_ok=True)
    dest = out / "review.csv"
    if dest.exists():
        raise ValueError(
            "review.csv already exists. Choose a new output folder and pass --review to reuse decisions."
        )
    groups, names = group(index.values())
    prior = defaultdict(list)
    if previous:
        with previous.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("Status", "checked").strip().lower() == "checked":
                    prior[key(r["Author"]), r["arXiv ID"], int(r["Version"])].append(r)
    if top_n:
        minimum = next_threshold(groups, prior, top_n)
        print(f"Top {top_n}: reviewing names with at least {minimum} papers.")
    selected = []
    for k in sorted(groups, key=lambda k: (-len(groups[k]), k)):
        if len(groups[k]) < minimum:
            break
        name = names[k].most_common(1)[0][0]
        for p in sorted(groups[k], key=lambda p: p.date):
            selected.append((name, p))
    queue = out / "candidates.csv"
    write(
        queue,
        FIELDS[:3],
        [
            [a, p.id, p.version]
            for a, p in selected
            if not prior[key(a), p.id, p.version]
        ],
    )
    if pdfs:
        failed = collect(queue, pdfs)
    rows = []
    for name, p in selected:
        known = prior[key(name), p.id, p.version]
        if known:
            rows.extend(
                [
                    [r.get(k, "") for k in FIELDS[:7]]
                    + ["checked", "", r.get("Review method", "")]
                    for r in known
                ]
            )
            continue
        v = p.version
        hints = ""
        digest = ""
        if pdfs and p.id not in failed:
            stem = p.id.replace("/", "_")
            txt = pdfs / (stem + ".txt")
            pdf = pdfs / (stem + ".pdf")
            if txt.exists() and pdf.exists():
                text = txt.read_text(encoding="utf8", errors="replace")
                match = re.search(re.escape(p.id) + r"v(\d+)", text)
                if match:
                    v = int(match[1])
                with pdf.open("rb") as f:
                    digest = hashlib.file_digest(f, "sha256").hexdigest()
                pages = text.split("\f")
                lines = "\n".join(pages[:2] + pages[-3:]).splitlines()
                hints = " | ".join(
                    dict.fromkeys(
                        " ".join(l.split())
                        for l in lines
                        if re.search(
                            r"university|institute|college|universit[eé]|学院|大学",
                            l,
                            re.I,
                        )
                        and "@" not in l
                    )
                )[:1200]
        rows.append(
            [
                name,
                p.id,
                p.version,
                v,
                "",
                f"https://arxiv.org/pdf/{p.id}v{v}",
                digest,
                "pending",
                hints,
                "",
            ]
        )
    write(dest, FIELDS, rows)
    print(
        f"{len(rows)} rows at {dest}. Check the PDF before changing Status to checked."
    )
