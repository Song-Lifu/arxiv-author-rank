import gzip
import hashlib
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import timedelta
from http.client import HTTPException

MATH = [
    "math." + s
    for s in "AC AG AP AT CA CO CT CV DG DS FA GM GN GR GT HO IT KT LO MG MP NA NT OA OC PR QA RA RT SG SP ST".split()
]
last = 0


def request(query, start, size, cache):
    global last
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        dict(
            search_query=query,
            start=start,
            max_results=size,
            sortBy="submittedDate",
            sortOrder="ascending",
        )
    )
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + ".xml.gz")
    for attempt in range(5):
        try:
            saved = path.exists()
            if saved:
                data = gzip.decompress(path.read_bytes())
            else:
                time.sleep(max(0, last + 3.2 - time.monotonic()))
                try:
                    with urllib.request.urlopen(url, timeout=100) as response:
                        data = response.read()
                finally:
                    last = time.monotonic()
            root = ET.fromstring(data)
            total = int(root.findtext("{*}totalResults"))
            entries = root.findall("{*}entry")
            if (
                int(root.findtext("{*}startIndex")) != start
                or any("/abs/" not in e.findtext("{*}id", "") for e in entries)
                or len(entries) != min(size, total - start)
            ):
                raise ValueError(f"page mismatch {start=} {total=} got {len(entries)}")
            if not saved:
                temp = path.with_suffix(".tmp")
                temp.write_bytes(gzip.compress(data, compresslevel=4))
                temp.replace(path)
            return total, entries, path.name, root.findtext("{*}updated")
        except (
            OSError,
            HTTPException,
            EOFError,
            ET.ParseError,
            ValueError,
            TypeError,
        ) as exc:
            print(query, start, exc, flush=True)
            if path.exists():
                path.replace(path.with_suffix(".invalid"))
            if attempt == 4:
                raise
            delay = getattr(exc, "headers", {}).get("Retry-After", "0")
            time.sleep(max(4 * 2**attempt, int(delay) if delay.isdigit() else 0))


def query(cats, a, b):
    term = " OR ".join("cat:" + c for c in cats)
    if len(cats) > 1:
        term = "(" + term + ")"
    return f"{term} AND submittedDate:[{a:%Y%m%d}0000 TO {b:%Y%m%d}2359]"


def harvest(cats, a, b, cache, size=1500):
    cache.mkdir(parents=True, exist_ok=True)
    while a <= b:
        end = min(a + timedelta(days=6), b)
        q = query(cats, a, end)
        offset = 0
        expected = None
        while True:
            n, entries, file, timestamp = request(q, offset, size, cache)
            print(a, end, offset, len(entries), n, timestamp, flush=True)
            if expected is not None and expected != n:
                raise ValueError("total changed, refresh snapshot")
            expected = n
            if n >= 30000:
                if end == a:
                    raise ValueError("daily cap exceeded")
                for i in range((end - a).days + 1):
                    day = a + timedelta(days=i)
                    yield from harvest(cats, day, day, cache, size)
                break
            yield (
                a,
                end,
                entries,
                dict(
                    query=q,
                    start=offset,
                    total=n,
                    rows=len(entries),
                    file=file,
                    updated=timestamp,
                ),
            )
            offset += len(entries)
            if offset == n:
                break
        a = end + timedelta(days=1)


def boundaries(cats, a, b, cache, days=None):
    # Some arXiv range queries stop at 23:59:00. Cover every seam explicitly.
    days = (
        sorted(days)
        if days
        else [min(a + timedelta(days=i + 6), b) for i in range(0, (b - a).days + 1, 7)]
    )
    for i in range(0, len(days), 15):
        block = days[i : i + 15]
        terms = " OR ".join(
            f"submittedDate:[{d:%Y%m%d}2359 TO {d + timedelta(days=1):%Y%m%d}0000]"
            for d in block
        )
        q = "(" + " OR ".join("cat:" + c for c in cats) + ") AND (" + terms + ")"
        n, entries, file, stamp = request(q, 0, 1500, cache)
        if n > len(entries):
            raise ValueError("boundary query truncated")
        yield (
            entries,
            dict(
                query=q,
                start=0,
                total=n,
                rows=n,
                file=file,
                updated=stamp,
                boundary=True,
            ),
        )
