"""Targeted downloads only. See https://info.arxiv.org/help/bulk_data.html#play-nice."""

import csv
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor


def extract(item):
    cache, pid, version, attempt = item
    stem = pid.replace("/", "_")
    pdf = cache / (stem + ".pdf")
    txt = cache / (stem + ".txt")
    tmp = pdf.with_suffix(".part")
    target = (
        pid + "v" + version if attempt == 0 else pid if attempt == 1 else pid + "v1"
    )
    try:
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--max-time",
                "40",
                "https://export.arxiv.org/pdf/" + target,
                "-o",
                str(tmp),
            ],
            check=True,
        )
        data = subprocess.check_output(
            ["pdftotext", "-layout", str(tmp), "-"],
            timeout=30,
            stderr=subprocess.DEVNULL,
        )
        hit = re.search(re.escape(pid.encode()) + rb"v(\d+)", data)
        if not hit or not 1 <= int(hit[1]) <= int(version):
            raise ValueError("check version manually")
        tmp.replace(pdf)
        txt.write_bytes(data)
        return True
    except (subprocess.SubprocessError, ValueError) as exc:
        print(pid, exc, flush=True)
        return False
    finally:
        tmp.unlink(missing_ok=True)


def collect(source, cache):
    if not all(shutil.which(cmd) for cmd in ["curl", "pdftotext"]):
        raise ValueError("Install curl and Poppler or omit --pdf-cache")
    cache.mkdir(exist_ok=True, parents=True)
    queue = {}
    with source.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            pid, version = row["arXiv ID"], row["Version"]
            if (
                not re.fullmatch(r"(?:\d{4}\.\d{4,5}|[A-Za-z.-]+/\d{7})", pid)
                or not version.isdigit()
            ):
                raise ValueError("invalid arXiv ID or version")
            stem = pid.replace("/", "_")
            txt = cache / (stem + ".txt")
            if (cache / (stem + ".pdf")).is_file() and txt.is_file():
                hit = re.search(
                    re.escape(pid) + r"v(\d+)",
                    txt.read_text(encoding="utf8", errors="replace"),
                )
                if hit and 1 <= int(hit[1]) <= int(version):
                    continue
            queue[pid] = version
    with ThreadPoolExecutor(4) as pool:
        for attempt in range(3):
            failed = {}
            todo = list(queue.items())
            for i in range(0, len(todo), 4):
                batch = todo[i : i + 4]
                results = list(
                    pool.map(extract, [(cache, p, v, attempt) for p, v in batch])
                )
                failed.update({p: v for (p, v), ok in zip(batch, results) if not ok})
                print(i + len(batch), len(queue), len(failed), flush=True)
                time.sleep(1.1 if all(results) else 6)
            if not failed:
                return set()
            queue = failed
    print("Inspect these PDFs manually:", *queue)
    return set(queue)
