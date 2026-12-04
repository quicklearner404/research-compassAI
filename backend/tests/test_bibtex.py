from types import SimpleNamespace

from backend.research.bibtex import citation_key, escape_latex, to_bibtex
from backend.tests.auth_helpers import auth_headers


def paper(**kw):
    base = dict(title="Attention Is All You Need", authors=["Ashish Vaswani"], year=2017,
                venue=None, doi=None, arxiv_id=None, url=None)
    return SimpleNamespace(**{**base, **kw})


def test_citation_key():
    assert citation_key(["Ashish Vaswani"], 2017, "Attention Is All You Need") == "vaswani2017attention"
    assert citation_key(["José Müller"], None, "The Ölympics of NLP") == "muller" + "olympics"
    assert citation_key([], 2020, "!!!") == "anon2020paper"


def test_escapes_latex_injection():
    hostile = r"Nice}, note = {pwned} \input{/etc/passwd} 100% & $x_1$ #1 ~^"

    escaped = escape_latex(hostile)

    assert "\\input" not in escaped.replace(r"\textbackslash{}input", "")
    assert r"\}" in escaped and r"\{" in escaped
    assert r"\%" in escaped and r"\&" in escaped and r"\$" in escaped and r"\_" in escaped
    # Every brace is escaped, so a field can never be closed early.
    assert escaped.replace(r"\{", "").replace(r"\}", "").replace("{}", "").count("{") == 0


def test_entry_types_and_duplicate_keys():
    bib = to_bibtex([
        paper(arxiv_id="1706.03762", venue="arXiv"),
        paper(venue="NeurIPS", doi="10.5555/3295222.3295349", title="Attention again"),
    ])

    assert "@misc{vaswani2017attention," in bib
    assert "eprint = {1706.03762}" in bib
    assert "@article{vaswani2017attentiona," in bib
    assert "journal = {NeurIPS}" in bib


def test_empty_library_exports_empty_file():
    assert to_bibtex([]) == ""


def test_export_endpoint(client):
    headers = auth_headers("bib-user")
    project = client.post("/projects", json={"title": "My FYP: RAG / eval"}, headers=headers).json()
    client.post(f"/projects/{project['id']}/papers", json={
        "title": "Attention Is All You Need", "authors": ["Ashish Vaswani"], "year": 2017,
        "arxiv_id": "1706.03762",
    }, headers=headers)

    response = client.get(f"/projects/{project['id']}/export/bibtex", headers=headers)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-bibtex")
    assert 'filename="My-FYP-RAG-eval.bib"' in response.headers["content-disposition"]
    assert "@misc{vaswani2017attention," in response.text
    assert client.get(f"/projects/{project['id']}/export/bibtex",
                      headers=auth_headers("someone-else")).status_code == 404
