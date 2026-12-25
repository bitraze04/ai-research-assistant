"""Parsing, chunking, retrieval, the search tool and citations."""

import json

import httpx
import pytest

from app.application.rag.chunking import MAX_CHARS, chunk_blocks
from app.application.rag.citations import SourceCollector, resolve_citations, strip_citations
from app.application.rag.parsing import DOCX, MARKDOWN, PDF, TEXT, Block, parse_document
from app.application.rag.retrieval import Retriever, reciprocal_rank_fusion
from app.domain.dtos.retrieval import RetrievedPassage
from app.domain.exceptions.documents import EmbeddingError
from app.domain.interfaces.llm_provider import ToolCall
from app.infrastructure.embeddings.providers import OpenAICompatibleEmbeddingProvider
from app.infrastructure.vectorstore.chunk_repository import ChunkRepository
from app.shared.constants.prompts import NO_TOOLS_LEFT_PROMPT
from tests.api.v1.test_documents import BASE, upload
from tests.files import make_docx, make_pdf

CHAT = "/api/v1/chat/sessions"


def parse(tmp_path, data: bytes, content_type: str):
    path = tmp_path / "file"
    path.write_bytes(data)
    return parse_document(path, content_type, max_pages=10)


# --- parsing ----------------------------------------------------------------------


def test_pdf_keeps_page_numbers_and_rejoins_hyphens(tmp_path):
    parsed = parse(tmp_path, make_pdf(["First page about retrie-\nval.", "Second page."]), PDF)
    assert parsed.page_count == 2
    assert [(b.page, b.text) for b in parsed.blocks] == [(1, "First page about retrieval."), (2, "Second page.")]


def test_docx_reads_headings_and_tables_in_order(tmp_path):
    blocks = parse(tmp_path, make_docx(), DOCX).blocks
    assert [b.text for b in blocks] == [
        "Handbook", "Holidays", "Every employee receives 27 days of paid leave.", "Region | Days\nNorway | 31",
    ]
    assert blocks[-1].heading == "Holidays"


def test_markdown_headings_ignore_code(tmp_path):
    text = b"intro\n\n# One\n\nbody\n\n```\n# not a heading\n```\n\n## Two ##\nmore"
    blocks = parse(tmp_path, text, MARKDOWN).blocks
    assert blocks[0].heading is None
    assert {b.heading for b in blocks[1:]} == {"One", "Two"}


def test_text_is_safe_to_store(tmp_path):
    (block,) = parse(tmp_path, "a\x01b\u00a0c".encode(), TEXT).blocks
    assert block.text == "ab c"


# --- chunking ---------------------------------------------------------------------


def test_chunks_cover_everything_within_the_size_limit():
    words = [f"word{i}" for i in range(3000)]
    blocks = [Block(" ".join(words[i : i + 100]) + ".", page=i // 500 + 1) for i in range(0, 3000, 100)]
    chunks = chunk_blocks(blocks)
    assert all(len(c.content) <= MAX_CHARS for c in chunks)
    found = " ".join(c.content for c in chunks)
    assert all(f"{w}" in found for w in words)
    assert (chunks[0].page_start, chunks[-1].page_end) == (1, 6)
    # Neighbours overlap, so a sentence at a boundary keeps its context.
    assert chunks[1].content.split()[0] in chunks[0].content


@pytest.mark.parametrize("text", ["x" * 5000, "Sentence one. " * 500, "line\n" * 2000])
def test_oversized_paragraphs_are_split(text):
    chunks = chunk_blocks([Block(text)])
    assert len(chunks) > 1 and all(0 < len(c.content) <= MAX_CHARS for c in chunks)


def test_sections_start_new_chunks():
    chunks = chunk_blocks([Block("a " * 200, heading="A"), Block("b " * 200, heading="B")])
    assert [c.heading for c in chunks] == ["A", "B"]
    assert "a" not in chunks[1].content


# --- ranking and citations ----------------------------------------------------------


def test_rrf_prefers_items_found_by_both():
    assert reciprocal_rank_fusion([[1, 2, 3], [4, 2, 5]])[0] == 2


def passage(chunk_id: int) -> RetrievedPassage:
    return RetrievedPassage(chunk_id, None, f"{chunk_id}.txt", "text", None, None, None)


def collector(count: int) -> SourceCollector:
    sources = SourceCollector()
    for i in range(1, count + 1):
        assert sources.label(passage(i)) == f"S{i}"
    return sources


def test_collector_reuses_labels():
    assert collector(3).label(passage(2)) == "S2"


@pytest.mark.parametrize(
    "text,expected,cited",
    [
        ("A [S2]. B [S1]. C [S2].", "A [S1]. B [S2]. C [S1].", [2, 1]),
        ("A [S1, S3].", "A [S1][S2].", [1, 3]),
        ("A\u3010S3\u3011.", "A[S1].", [3]),
        ("Invented [S9]. Real [S1].", "Invented. Real [S1].", [1]),
        ("Mixed [S1; S9].", "Mixed [S1].", [1]),
        ("Plain [1] and arr[0].", "Plain [1] and arr[0].", []),
    ],
)
def test_resolve_citations(text, expected, cited):
    resolved, passages = resolve_citations(text, collector(3))
    assert (resolved, [p.chunk_id for p in passages]) == (expected, cited)


def test_strip_citations():
    assert strip_citations("A [S1][S2]. B [1].") == "A. B [1]."


# --- embeddings over HTTP -------------------------------------------------------------


def test_openai_compatible_embeddings():
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        requests.append(body)
        data = [{"index": i, "object": "embedding", "embedding": [2.0] + [0.0] * 383} for i in range(len(body["input"]))]
        return httpx.Response(200, json={"object": "list", "model": "m", "data": data[::-1],
                                         "usage": {"prompt_tokens": 1, "total_tokens": 1}})

    def provider(key="k", respond=handler):
        client = httpx.Client(transport=httpx.MockTransport(respond))
        return OpenAICompatibleEmbeddingProvider(api_key=key, base_url="http://x/v1", model="m", http_client=client)

    assert provider().embed_query("hi") == [1.0] + [0.0] * 383  # normalised
    assert requests[0]["dimensions"] == 384
    assert len(provider().embed_passages(["t"] * 70)) == 70
    with pytest.raises(EmbeddingError, match="API_KEY"):
        provider(key="").embed_query("hi")
    with pytest.raises(EmbeddingError) as error:
        provider(respond=lambda r: httpx.Response(400, json={"error": {"message": "secret"}})).embed_query("hi")
    assert "secret" not in str(error.value)


def test_reranker_reorders_candidates(client, alice, session_factory, embedder):
    from app.domain.entities.user import User

    for i in range(3):
        upload(client, alice, f"{i}.txt", f"apple number {i}".encode())

    class PreferTwo:
        def scores(self, query, texts):
            return [1.0 if "2" in t else 0.0 for t in texts]

    with session_factory() as db:
        user = db.query(User).one()
        (best,) = Retriever(embedder, PreferTwo()).search(ChunkRepository(db), user.id, "apple", limit=1)
        assert best.filename == "2.txt"

        class Broken:
            def scores(self, query, texts):
                raise RuntimeError("model missing")

        assert len(Retriever(embedder, Broken()).search(ChunkRepository(db), user.id, "apple")) == 3


# --- asking about documents ---------------------------------------------------------


def search(query, id="c1", **args):
    return ToolCall(id=id, name="search_documents", arguments=json.dumps({"query": query, **args}))


def ask(client, headers, content="What is the refund period?", sid=None):
    sid = sid or client.post(CHAT, json={}, headers=headers).json()["id"]
    response = client.post(f"{CHAT}/{sid}/ask", json={"content": content}, headers=headers)
    return sid, response


def tool_result(fake_llm, call=1) -> dict:
    return json.loads(fake_llm.calls[call]["messages"][-1].content)


def test_answer_with_citations_is_stored(client, alice, fake_llm):
    doc = upload(client, alice, "policy.pdf", make_pdf(["Cover", "Refunds are accepted within 30 days."]))
    fake_llm.script([search("refund period")], "You have 30 days [S1]. Also free shipping [S7].")
    sid, response = ask(client, alice)
    message = response.json()["assistant_message"]

    (shown,) = tool_result(fake_llm)["passages"]
    assert shown["label"] == "S1" and shown["document"] == "policy.pdf" and shown["page"] == "1-2"
    assert message["content"] == "You have 30 days [S1]. Also free shipping."
    (citation,) = message["citations"]
    assert citation["marker"] == 1 and citation["document_id"] == doc["id"]
    assert (citation["filename"], citation["page_start"], citation["page_end"]) == ("policy.pdf", 1, 2)
    assert "30 days" in citation["snippet"]
    # The same after a reload.
    assert client.get(f"{CHAT}/{sid}", headers=alice).json()["messages"][1] == message

    # Old markers aren't shown to the model in the next turn.
    ask(client, alice, "Thanks", sid)
    history = [m.content for m in fake_llm.calls[-1]["messages"] if m.role == "assistant"]
    assert history == ["You have 30 days. Also free shipping."]


def test_labels_continue_across_searches(client, alice, fake_llm):
    upload(client, alice, "a.txt", b"apples are red")
    upload(client, alice, "b.txt", b"bananas are yellow")
    fake_llm.script([search("apples", limit=1)], [search("bananas", limit=1, id="c2")], "Yellow [S2], red [S1].")
    _, response = ask(client, alice, "Colours?")
    citations = response.json()["assistant_message"]["citations"]
    assert [(c["marker"], c["filename"]) for c in citations] == [(1, "b.txt"), (2, "a.txt")]


def test_model_is_told_when_searching_again_is_pointless(client, alice, fake_llm):
    upload(client, alice)
    searches = [[search("refunds", id=f"c{i}")] for i in range(4)]
    fake_llm.script(*searches, "Nothing more.")
    _, response = ask(client, alice)
    assert response.status_code == 200
    assert "note" not in tool_result(fake_llm, 1) and "already seen" in tool_result(fake_llm, 2)["note"]
    last = fake_llm.calls[4]
    assert last["tool_choice"] == "none" and last["messages"][-1].content == NO_TOOLS_LEFT_PROMPT


def test_search_never_returns_another_users_passages(client, alice, bob, fake_llm):
    secret = upload(client, bob, "bob.txt", b"The vault password is swordfish.")
    upload(client, alice, "alice.txt", b"Gardening notes about a password manager.")
    fake_llm.script([search("vault password swordfish")], "ok")
    ask(client, alice)
    assert [p["document"] for p in tool_result(fake_llm)["passages"]] == ["alice.txt"]
    # Not even by naming the document.
    fake_llm.calls.clear()
    fake_llm.script([search("vault password swordfish", document_ids=[secret["id"]])], "ok")
    ask(client, alice)
    assert tool_result(fake_llm)["passages"] == []


def test_search_can_be_limited_to_documents(client, alice, fake_llm):
    upload(client, alice, "a.txt", b"shared topic alpha")
    wanted = upload(client, alice, "b.txt", b"shared topic beta")
    fake_llm.script([search("shared topic", document_ids=[wanted["id"]])], "ok")
    ask(client, alice)
    assert [p["document"] for p in tool_result(fake_llm)["passages"]] == ["b.txt"]


def test_search_tool_reports_an_embedding_outage(client, alice, fake_llm, embedder):
    upload(client, alice)
    embedder.fail = True
    fake_llm.script([search("refunds")], "Search is down.")
    _, response = ask(client, alice)
    assert response.json()["tool_calls"][0]["error_code"] == "tool_error"


def test_largest_result_reaches_the_model_whole(client, alice, fake_llm):
    text = "\n\n".join(f'Item {i}: "quoted" refund text. ' * 12 for i in range(60))
    upload(client, alice, "long.txt", text.encode())
    fake_llm.script([search("refund text", limit=6)], "ok")
    ask(client, alice)
    assert len(tool_result(fake_llm)["passages"]) == 6


def test_deleting_a_document_erases_cited_text(client, alice, fake_llm):
    doc = upload(client, alice)
    fake_llm.script([search("refunds")], "30 days [S1].")
    sid, _ = ask(client, alice)
    client.delete(f"{BASE}/{doc['id']}", headers=alice)
    (citation,) = client.get(f"{CHAT}/{sid}", headers=alice).json()["messages"][1]["citations"]
    assert (citation["document_id"], citation["snippet"], citation["filename"]) == (None, "", "notes.txt")
