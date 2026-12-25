import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from scraper import parse_articles, fetch_law, scrape_all

FIXTURE = (Path(__file__).parent / "fixtures/sample_law.html").read_text(encoding="utf-8")
SLUG = "water_pollution_act"
LAW_NAME = "水污染防治法"
DOMAIN = "廢水"


def test_parse_articles_returns_list_of_dicts():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN)
    assert isinstance(result, list)
    assert len(result) >= 1


def test_parse_articles_has_required_keys():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN)
    keys = {"text", "law_name", "article_no", "domain", "source"}
    for item in result:
        assert keys.issubset(item.keys()), f"missing keys in {item}"


def test_parse_articles_domain_set_correctly():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN)
    assert all(r["domain"] == DOMAIN for r in result)


def test_parse_articles_skips_attachments():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN)
    for r in result:
        assert len(r["text"].strip()) >= 5, f"text too short: {r['text']!r}"
        assert "┌" not in r["text"], "attachment table leaked into chunk"


def test_parse_articles_skips_deleted_article():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN)
    for r in result:
        assert "（刪除）" not in r["text"], f"deleted article not skipped: {r}"


def test_scrape_all_saves_checkpoint_per_law(tmp_path):
    law = {"slug": SLUG, "name": LAW_NAME, "url": "https://example.com", "domain": DOMAIN}
    with patch("scraper.fetch_law", return_value=FIXTURE):
        with patch("scraper.time.sleep"):
            scrape_all([law], save_dir=tmp_path)
    checkpoint = tmp_path / f"{SLUG}.json"
    assert checkpoint.exists(), "checkpoint file not created"
    data = json.loads(checkpoint.read_text(encoding="utf-8"))
    assert len(data) >= 1
    assert data[0]["source"] == SLUG


def test_scrape_all_loads_from_checkpoint_without_fetching(tmp_path):
    law = {"slug": SLUG, "name": LAW_NAME, "url": "https://example.com", "domain": DOMAIN}
    cached = [{"text": "cached", "law_name": LAW_NAME, "article_no": "第 1 條",
               "domain": DOMAIN, "source": SLUG}]
    (tmp_path / f"{SLUG}.json").write_text(json.dumps(cached, ensure_ascii=False), encoding="utf-8")
    with patch("scraper.fetch_law") as mock_fetch:
        with patch("scraper.time.sleep"):
            result = scrape_all([law], save_dir=tmp_path)
    mock_fetch.assert_not_called()
    assert result == cached


def test_parse_articles_keeps_attachment_when_strip_tables_false():
    result = parse_articles(FIXTURE, SLUG, LAW_NAME, DOMAIN, strip_tables=False)
    # 第 5 條 has 附表一 content with ┌ — should NOT be stripped
    article_5 = next((r for r in result if "第 5 條" in r["article_no"]), None)
    assert article_5 is not None, "第 5 條 should be present"
    assert "┌" in article_5["text"], "table content should be retained when strip_tables=False"


def test_scrape_all_passes_strip_tables_false(tmp_path):
    law = {"slug": SLUG, "name": LAW_NAME, "url": "https://example.com",
           "domain": DOMAIN, "strip_tables": False}
    with patch("scraper.fetch_law", return_value=FIXTURE):
        with patch("scraper.time.sleep"):
            result = scrape_all([law], save_dir=tmp_path)
    article_5 = next((r for r in result if "第 5 條" in r["article_no"]), None)
    assert article_5 is not None
    assert "┌" in article_5["text"], "table content should be retained via scrape_all strip_tables=False"


def test_scrape_law_raises_on_404():
    with patch("scraper.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = Exception("404 Not Found")
        mock_get.return_value = mock_resp
        with pytest.raises(Exception, match="404"):
            fetch_law("https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=INVALID")
