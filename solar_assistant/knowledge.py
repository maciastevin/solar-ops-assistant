"""Document search that applies permissions before it ranks anything."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOP = set(
    "a an and are as at be before by can do does for from get give have how i if in is it "
    "many me much my of on or our please should tell that the there they this to us we what "
    "when which who will with you your about long".split()
)


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    section: str
    text: str
    roles: frozenset


def terms(text):
    """Lowercase words with a light plural/tense trim."""
    out = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOP:
            continue
        for end in ("ing", "ed", "es", "s"):
            if word.endswith(end) and len(word) - len(end) >= 4:
                word = word[: -len(end)]
                break
        out.append(word)
    return out


def load(folder):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        _, head, body = path.read_text().split("---", 2)
        meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
        roles = frozenset(r.strip() for r in meta["roles"].split(","))
        for part in body.split("\n## ")[1:]:
            section, text = part.split("\n", 1)
            slug = re.sub(r"[^a-z0-9]+", "-", section.lower()).strip("-")
            chunks.append(
                Chunk(f"{path.stem}#{slug}", meta["title"], section, text.strip(), roles)
            )
    return chunks


class Knowledge:
    def __init__(self, chunks, min_coverage=0.5):
        self.chunks = chunks
        self.min_coverage = min_coverage

    def visible(self, role):
        return [c for c in self.chunks if role in c.roles]

    def search(self, query, role, limit=3):
        """BM25 over only what this role may read.

        Word statistics also come only from visible chunks, so a hidden
        document can't influence scores and give itself away.
        """
        pool = self.visible(role)
        wanted = set(terms(query))
        if not pool or not wanted:
            return []
        bags = [Counter(terms(f"{c.title} {c.section} {c.text}")) for c in pool]
        average = sum(sum(b.values()) for b in bags) / len(bags)
        idf = {}
        for t in wanted:
            seen = sum(1 for b in bags if t in b)
            idf[t] = math.log(1 + (len(bags) - seen + 0.5) / (seen + 0.5))
        total = sum(idf.values())
        ranked = []
        for chunk, bag in zip(pool, bags):
            # How much of the question does this section actually cover?
            if sum(idf[t] for t in wanted if t in bag) / total < self.min_coverage:
                continue
            size = sum(bag.values())
            score = sum(
                idf[t] * bag[t] * 2.2 / (bag[t] + 1.2 * (0.25 + 0.75 * size / average))
                for t in wanted
            )
            ranked.append((score, chunk))
        ranked.sort(key=lambda pair: -pair[0])
        return [chunk for _, chunk in ranked[:limit]]
