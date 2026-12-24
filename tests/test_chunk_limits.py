import pytest

from app.corpus import Document
from app.rag.index import chunk_documents


def test_chunk_limits_preserve_words_and_source():
    docs = [
        Document("one", "Title", "alpha beta gamma delta\n\nepsilon"),
        Document("two", "Next", "😀" * 23),
    ]
    chunks = chunk_documents(docs, max_chars=10)
    assert [c.text for c in chunks[:3]] == ["alpha beta", "gamma", "delta"]
    assert [c.doc_id for c in chunks] == ["one"] * 4 + ["two"] * 3
    assert all(0 < len(c.text) <= 10 for c in chunks)
    assert "".join(c.text for c in chunks if c.doc_id == "two") == docs[1].body
    assert chunks[-1].title == "Next"


def test_short_paragraphs_pack_together_within_limit():
    doc = Document("one", "Title", "one\n\ntwo\n\nthree")
    assert [c.text for c in chunk_documents([doc], 8)] == ["one\n\ntwo", "three"]


@pytest.mark.parametrize("limit", [0, -1, 1.5, True])
def test_invalid_limits_are_rejected(limit):
    with pytest.raises(ValueError, match="positive integer"):
        chunk_documents([], max_chars=limit)


@pytest.mark.parametrize("sep", ["\n", "\t", "\u00a0"])
def test_whitespace_boundaries_keep_terms_searchable(sep):
    from app.rag.index import TfidfIndex

    doc = Document("one", "Title", sep.join(["x" * 795, "salary", "compensation"]))
    chunks = chunk_documents([doc])
    result = TfidfIndex(chunks).search("salary", 5)
    assert len(result) == 1
    assert result[0].text.startswith("salary")
