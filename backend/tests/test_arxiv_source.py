import asyncio

import httpx
import pytest

from backend.research.sources.arxiv import ArxivSource, build_query
from backend.research.sources.base import SourceError, make_client

FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2005.11401v4</id>
    <published>2020-05-22T17:34:52Z</published>
    <title>Retrieval-Augmented Generation for
      Knowledge-Intensive NLP Tasks</title>
    <summary>  Large pre-trained language models have been shown to store knowledge. </summary>
    <author><name>Patrick Lewis</name></author>
    <author><name>Ethan Perez</name></author>
    <link title="pdf" href="http://arxiv.org/pdf/2005.11401v4" rel="related"/>
  </entry>
</feed>"""

BILLION_LAUGHS = b"""<?xml version="1.0"?>
<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;">]>
<feed xmlns="http://www.w3.org/2005/Atom"><title>&lol2;</title></feed>"""


def _source(body: bytes):
    return ArxivSource(make_client(httpx.MockTransport(lambda r: httpx.Response(200, content=body))))


def test_build_query_ands_terms_and_strips_syntax():
    assert build_query("RAG evaluation") == "all:rag AND all:evaluation"
    assert build_query('ti:"x" OR (au:hacker)') == "all:ti AND all:x AND all:au AND all:hacker"
    assert build_query("!!!") == ""


def test_parses_feed():
    [paper] = asyncio.run(_source(FEED).search("rag", 5))

    assert paper.title == "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
    assert paper.arxiv_id == "2005.11401"
    assert paper.year == 2020
    assert paper.authors == ["Patrick Lewis", "Ethan Perez"]
    assert paper.url == "https://arxiv.org/abs/2005.11401v4"
    assert paper.sources == {"arxiv": 1}


def test_rejects_xml_entity_expansion():
    with pytest.raises(SourceError):
        asyncio.run(_source(BILLION_LAUGHS).search("rag", 5))


def test_empty_query_skips_the_request():
    def handler(request):
        raise AssertionError("should not be called")

    source = ArxivSource(make_client(httpx.MockTransport(handler)))
    assert asyncio.run(source.search("???", 5)) == []
