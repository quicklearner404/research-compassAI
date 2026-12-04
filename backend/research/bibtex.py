"""
BibTeX export for a project's library.

Paper metadata comes from external APIs, so every value is escaped for
LaTeX. Without that, a title such as `\\input{/etc/passwd}` or
`}, note = {...` would run commands or rewrite fields when the student
compiles their thesis.
"""

import re
import unicodedata
from collections.abc import Iterable

_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}
_LATEX_RE = re.compile("|".join(re.escape(c) for c in _LATEX_ESCAPES))
_STOPWORDS = {"a", "an", "the", "on", "of", "for", "in", "and", "to", "with", "towards"}


def escape_latex(value: str) -> str:
    value = " ".join(value.split())  # no newlines inside a field
    return _LATEX_RE.sub(lambda m: _LATEX_ESCAPES[m.group()], value)


def _ascii_word(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]", "", folded).lower()


def citation_key(authors: list[str], year: int | None, title: str) -> str:
    """vaswani2017attention: first author's surname, year, first content word."""
    surname = _ascii_word(authors[0].split()[-1]) if authors and authors[0].split() else ""
    words = [w for w in (_ascii_word(t) for t in title.split()) if w and w not in _STOPWORDS]
    return f"{surname or 'anon'}{year or ''}{words[0] if words else 'paper'}"


def _entry(paper, key: str) -> str:
    is_preprint_only = paper.arxiv_id and (not paper.venue or paper.venue.lower() == "arxiv")
    kind = "misc" if is_preprint_only or not paper.venue else "article"

    fields: list[tuple[str, str]] = [("title", "{" + escape_latex(paper.title) + "}")]
    if paper.authors:
        fields.append(("author", " and ".join(escape_latex(a) for a in paper.authors)))
    if paper.year:
        fields.append(("year", str(paper.year)))
    if kind == "article":
        fields.append(("journal", escape_latex(paper.venue)))
    if paper.doi:
        fields.append(("doi", escape_latex(paper.doi)))
    if paper.arxiv_id:
        fields += [("eprint", escape_latex(paper.arxiv_id)), ("archiveprefix", "arXiv")]
    if paper.url:
        fields.append(("url", escape_latex(paper.url)))

    body = ",\n".join(f"  {name} = {{{value}}}" for name, value in fields)
    return f"@{kind}{{{key},\n{body}\n}}"


def to_bibtex(papers: Iterable) -> str:
    """Render papers (anything with Paper-like attributes) as a .bib file."""
    used: dict[str, int] = {}
    entries = []
    for paper in papers:
        base = citation_key(paper.authors, paper.year, paper.title)
        count = used.get(base, 0)
        used[base] = count + 1
        key = base if count == 0 else f"{base}{chr(ord('a') + count - 1) if count <= 26 else count}"
        entries.append(_entry(paper, key))
    return "\n\n".join(entries) + ("\n" if entries else "")
