"""Tests for index_laws.py --with-tables flag behaviour."""
import sys
from unittest.mock import patch, MagicMock

# index_laws uses argparse and imports heavy deps at module level;
# we test the flag wiring by patching everything external.


def _run_main(argv):
    """Run index_laws.main() with the given argv list."""
    import importlib
    import index_laws
    importlib.reload(index_laws)   # fresh module state each call
    with patch.object(sys, "argv", ["index_laws.py"] + argv):
        index_laws.main()


def test_with_tables_calls_scrape_pdf_attachments(tmp_path):
    fake_articles = [{"text": "t", "law_name": "n", "article_no": "1",
                      "domain": "廢水", "source": "s"}]
    fake_agent = MagicMock()
    fake_agent.retriever.collection.count.return_value = 1
    fake_agent.retriever.search.return_value = []

    with patch("scraper.scrape_all", return_value=fake_articles), \
         patch("rag_qa_agent.QAAgent", return_value=fake_agent), \
         patch("pdf_table_parser.scrape_pdf_attachments", return_value=[]) as mock_scrape, \
         patch("index_laws.SCRAPE_CACHE", tmp_path):
        _run_main(["--standards", "--with-tables"])

    assert mock_scrape.called, "--with-tables should call scrape_pdf_attachments"


def test_without_tables_does_not_call_scrape_pdf_attachments(tmp_path):
    fake_articles = [{"text": "t", "law_name": "n", "article_no": "1",
                      "domain": "廢水", "source": "s"}]
    fake_agent = MagicMock()
    fake_agent.retriever.collection.count.return_value = 1
    fake_agent.retriever.search.return_value = []

    with patch("scraper.scrape_all", return_value=fake_articles), \
         patch("rag_qa_agent.QAAgent", return_value=fake_agent), \
         patch("pdf_table_parser.scrape_pdf_attachments") as mock_scrape, \
         patch("index_laws.SCRAPE_CACHE", tmp_path):
        _run_main(["--standards"])

    mock_scrape.assert_not_called()


def test_with_tables_chunks_added_to_index(tmp_path):
    fake_articles = [{"text": "條文", "law_name": "放流水標準", "article_no": "第1條",
                      "domain": "廢水", "source": "effluent_standards"}]
    fake_table_chunk = {"text": "附表一（限值）：氟化物 15", "law_name": "放流水標準",
                        "article_no": "附表一", "domain": "廢水",
                        "source": "effluent_standards", "category": "attachment_table"}
    fake_agent = MagicMock()
    fake_agent.retriever.collection.count.return_value = 2
    fake_agent.retriever.search.return_value = []

    indexed = []

    def capture_index(articles):
        indexed.extend(articles)

    fake_agent.retriever.index_laws.side_effect = capture_index

    with patch("scraper.scrape_all", return_value=fake_articles), \
         patch("rag_qa_agent.QAAgent", return_value=fake_agent), \
         patch("pdf_table_parser.scrape_pdf_attachments", return_value=[fake_table_chunk]), \
         patch("index_laws.SCRAPE_CACHE", tmp_path):
        _run_main(["--standards", "--with-tables"])

    sources = [a["source"] for a in indexed]
    assert "effluent_standards" in sources
    categories = [a.get("category") for a in indexed]
    assert "attachment_table" in categories, "table chunks should be passed to index_laws"
