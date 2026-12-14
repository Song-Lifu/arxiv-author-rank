import fnmatch
import re
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime

ALIASES = {
    "cs.IT": "math.IT",
    "math-ph": "math.MP",
    "stat.TH": "math.ST",
    "cs.NA": "math.NA",
}


@dataclass(frozen=True)
class Paper:
    id: str
    version: int
    title: str
    abstract: str
    date: datetime
    authors: tuple
    primary: str
    cats: tuple


def parse(entry):
    def field(key):
        return " ".join(entry.findtext("{*}" + key).split())

    raw = field("id").split("/abs/")[1]
    pid, v = re.fullmatch(r"(.+?)v(\d+)", raw).groups()
    authors = tuple(
        " ".join(a.findtext("{*}name").split()) for a in entry.findall("{*}author")
    )
    cats = tuple(x.attrib["term"] for x in entry.findall("{*}category"))
    primary = entry.find("{*}primary_category").attrib["term"]
    if not authors or not all(authors) or primary not in cats:
        raise ValueError(raw)
    return Paper(
        pid,
        int(v),
        field("title"),
        field("summary"),
        datetime.fromisoformat(field("published")).astimezone(UTC),
        authors,
        primary,
        cats,
    )


def insert(index, paper):
    old = index.get(paper.id)
    if old and (
        old.date != paper.date or old.version == paper.version and old != paper
    ):
        raise ValueError("conflicting records " + paper.id)
    if not old or paper.version > old.version:
        index[paper.id] = paper


def matches(p, start, end, cats, keywords=()):
    body = (p.title + " " + p.abstract).casefold()
    return (
        start <= p.date.date() <= end
        and any(fnmatch.fnmatchcase(c, k) for c in p.cats for k in cats)
        and all(word.casefold() in body for word in keywords)
    )


def categories(p, patterns, aliases):
    result = set(p.cats)
    if aliases:
        result.update(ALIASES[c] for c in p.cats if c in ALIASES)
    return {c for c in result if any(fnmatch.fnmatchcase(c, k) for k in patterns)}


def key(name):
    return " ".join(unicodedata.normalize("NFC", name).casefold().split())


def candidates(name):
    # Only for inspection. Never used as an identity key.
    plain = "".join(
        c
        for c in unicodedata.normalize("NFD", key(name))
        if not unicodedata.combining(c)
    )
    parts = re.findall(r"[^\W_]+", plain)
    return (parts[0][0], parts[-1]) if parts else ("", plain)
