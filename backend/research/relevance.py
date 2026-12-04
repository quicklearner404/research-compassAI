"""Pick the library papers most relevant to a question (BM25 over title + abstract)."""

import math
import re
from collections import Counter
from collections.abc import Sequence

_STOP = set("""a an the of for in on to and or with by from at as is are was were be been
this that these those it its into via using use based how what which who why when where
do does can could should would about between than vs""".split())

K1, B = 1.4, 0.75
TITLE_WEIGHT = 2  # title words count twice


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP and len(t) > 1]


def rank_by_relevance(question: str, papers: Sequence, k: int) -> list:
    """Top-k papers for the question; ties keep library order."""
    if len(papers) <= k:
        return list(papers)
    docs = [tokens(p.title) * TITLE_WEIGHT + tokens(p.abstract or "") for p in papers]
    avg_len = sum(map(len, docs)) / len(docs) or 1
    df = Counter(t for d in docs for t in set(d))
    n = len(docs)
    query = set(tokens(question))

    def bm25(doc: list[str]) -> float:
        tf = Counter(doc)
        total = 0.0
        for term in query:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            freq = tf[term]
            total += idf * freq * (K1 + 1) / (freq + K1 * (1 - B + B * len(doc) / avg_len))
        return total

    order = sorted(range(n), key=lambda i: -bm25(docs[i]))
    return [papers[i] for i in order[:k]]
