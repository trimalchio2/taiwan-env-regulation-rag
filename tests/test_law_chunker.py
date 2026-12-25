from rag_qa_agent import LawChunker

SHORT = {
    "text": "本法所稱主管機關",  # 9 chars < 30
    "law_name": "水污染防治法",
    "article_no": "第 2 條",
    "domain": "廢水",
    "source": "water_pollution_act",
}
NORMAL = {
    "text": "事業排放廢水" * 20,  # 120 chars
    "law_name": "水污染防治法",
    "article_no": "第 3 條",
    "domain": "廢水",
    "source": "water_pollution_act",
}
LONG = {
    "text": "罰則條款內容" * 70,  # 420 chars > 400
    "law_name": "水污染防治法",
    "article_no": "第 56 條",
    "domain": "廢水",
    "source": "water_pollution_act",
}


def test_short_article_stays_as_own_chunk():
    chunks = LawChunker().chunk([SHORT, NORMAL])
    assert len(chunks) == 2
    assert chunks[0]["text"] == SHORT["text"]
    assert chunks[1]["text"] == NORMAL["text"]


def test_long_article_kept_intact():
    chunks = LawChunker().chunk([LONG])
    assert len(chunks) == 1
    assert chunks[0]["text"] == LONG["text"]


def test_chunk_has_required_metadata():
    chunks = LawChunker().chunk([NORMAL])
    assert chunks[0]["category"] == "law"
    assert chunks[0]["domain"] == "廢水"
    assert chunks[0]["law_name"] == "水污染防治法"
    assert chunks[0]["article_no"] == "第 3 條"


def test_chunk_preserves_existing_category():
    pdf_chunk = {**NORMAL, "category": "attachment_table"}
    chunks = LawChunker().chunk([pdf_chunk])
    assert chunks[0]["category"] == "attachment_table", \
        "LawChunker should not overwrite category when already set"


def test_chunk_defaults_category_to_law_when_absent():
    article_no_category = {k: v for k, v in NORMAL.items() if k != "category"}
    chunks = LawChunker().chunk([article_no_category])
    assert chunks[0]["category"] == "law"


def test_chunk_id_format():
    chunks = LawChunker().chunk([NORMAL])
    assert chunks[0]["id"].startswith("water_pollution_act_")


def test_two_normal_articles_stay_separate():
    chunks = LawChunker().chunk([NORMAL, NORMAL])
    assert len(chunks) == 2


def test_empty_input_returns_empty():
    assert LawChunker().chunk([]) == []


# ---------------------------------------------------------------------------
# RAGRetriever.search() domain filter
# ---------------------------------------------------------------------------

from unittest.mock import MagicMock, patch


def _make_retriever():
    """Build a RAGRetriever without loading the real embedding model or ChromaDB."""
    from rag_qa_agent import RAGRetriever
    r = object.__new__(RAGRetriever)
    r.collection = MagicMock()
    r.collection.count.return_value = 10
    mock_vec = MagicMock()
    mock_vec.tolist.return_value = [0.0] * 1024
    r.model = MagicMock()
    r.model.encode.return_value = mock_vec
    r.collection.query.return_value = {"metadatas": [[]], "documents": [[]]}
    return r


def test_search_with_domain_passes_where_filter():
    r = _make_retriever()
    r.search("排放標準", domain="廢水")
    call_kwargs = r.collection.query.call_args.kwargs
    assert call_kwargs.get("where") == {"domain": "廢水"}


def test_search_without_domain_uses_law_category_guard():
    r = _make_retriever()
    r.search("排放標準", domain=None)
    call_kwargs = r.collection.query.call_args.kwargs
    assert call_kwargs.get("where") == {"category": "law"}


# Bug 1: search() should return "law_name article_no" as citation, not raw source slug
def test_search_citation_includes_law_name_and_article_no():
    r = _make_retriever()
    r.collection.query.return_value = {
        "metadatas": [[{
            "source": "water_pollution_act",
            "law_name": "水污染防治法",
            "article_no": "第 3 條",
            "category": "law",
            "domain": "廢水",
            "hash": "",
        }]],
        "documents": [["事業排放廢水之水質不得超過放流水標準。"]],
    }
    results = r.search("排放標準")
    assert results[0][0] == "水污染防治法 第 3 條"
    assert results[0][1] == "事業排放廢水之水質不得超過放流水標準。"


def test_search_citation_falls_back_to_source_when_no_law_name():
    r = _make_retriever()
    r.collection.query.return_value = {
        "metadatas": [[{"source": "ep001", "category": "transcript", "hash": "abc"}]],
        "documents": [["內容片段"]],
    }
    results = r.search("查詢")
    assert results[0][0] == "ep001"


# Bug 2: generate_prompt() / ask() / ask_iterative() must forward domain to retriever.search()
def _make_qa_agent():
    from rag_qa_agent import QAAgent
    agent = object.__new__(QAAgent)
    agent.retriever = MagicMock()
    agent.retriever.search.return_value = []
    return agent


def test_generate_prompt_passes_domain_to_retriever():
    agent = _make_qa_agent()
    agent.generate_prompt("氨氮排放標準", domain="廢水")
    agent.retriever.search.assert_called_once_with("氨氮排放標準", top_k=5, domain="廢水")


def test_generate_prompt_without_domain_passes_none():
    agent = _make_qa_agent()
    agent.generate_prompt("查詢")
    agent.retriever.search.assert_called_once_with("查詢", top_k=5, domain=None)
