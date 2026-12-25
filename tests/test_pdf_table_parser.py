import io
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from pdf_table_parser import (
    convert_chinese_digits,
    extract_pdf_links,
    parse_pdf_table,
    table_rows_to_chunks,
    scrape_pdf_attachments,
)

# --- fixture HTML with PDF links (mimics 放流水標準 page structure) ---
FIXTURE_HTML = """
<html><body>
<div class="law-reg-content">
  <a href="LawGetFile.ashx?FileId=0000380980&amp;lan=C">附表一 晶圓製造及半導體製造業放流水水質項目及限值.PDF</a>
  <a href="LawGetFile.ashx?FileId=0000380981&amp;lan=C">附表二 光電材料及元件製造業放流水水質項目及限值.PDF</a>
  <a href="https://example.com/not-a-pdf">其他連結</a>
</div>
</body></html>
"""

FIXTURE_HTML_NO_PDFS = "<html><body><p>沒有附表</p></body></html>"


# ── convert_chinese_digits ───────────────────────────────────────────────────

def test_convert_single_digit():
    assert convert_chinese_digits("一") == "1"
    assert convert_chinese_digits("五") == "5"
    assert convert_chinese_digits("ㄧ") == "1"  # variant 一

def test_convert_two_digit_number():
    assert convert_chinese_digits("一五") == "15"
    assert convert_chinese_digits("五0") == "50"

def test_convert_decimal():
    assert convert_chinese_digits("三．0") == "3.0"
    assert convert_chinese_digits("0．0三") == "0.03"
    assert convert_chinese_digits("0．00五") == "0.005"

def test_convert_range():
    assert convert_chinese_digits("六．0⎯九．0") == "6.0⎯9.0"

def test_convert_positional_tens():
    assert convert_chinese_digits("三十八") == "38"
    assert convert_chinese_digits("十二") == "12"   # leading 十
    assert convert_chinese_digits("二十") == "20"   # trailing 十

def test_convert_positional_hundreds():
    assert convert_chinese_digits("一百") == "100"
    assert convert_chinese_digits("五百") == "500"
    assert convert_chinese_digits("一百一十三") == "113"

def test_convert_handles_space_within_numeral_sequence():
    # PDF column breaks can split 一百一十 三年 — space should be ignored within numeral spans
    assert convert_chinese_digits("一百一十 三年") == "113年"
    assert convert_chinese_digits("三十 八度") == "38度"

def test_convert_mixed_text_preserves_non_digits():
    assert convert_chinese_digits("氟鹽 一五") == "氟鹽 15"
    assert convert_chinese_digits("氨氮 ㄧ0") == "氨氮 10"
    assert convert_chinese_digits("攝氏三十八度") == "攝氏38度"
    assert convert_chinese_digits("十二月") == "12月"

def test_convert_arabic_unchanged():
    assert convert_chinese_digits("15 mg/L") == "15 mg/L"

def test_convert_date_becomes_arabic():
    result = convert_chinese_digits("中華民國一百一十三年")
    assert "1" in result and "1" in result  # digits converted

def test_convert_empty_string():
    assert convert_chinese_digits("") == ""


# ── extract_pdf_links ────────────────────────────────────────────────────────

def test_extract_pdf_links_returns_list():
    result = extract_pdf_links(FIXTURE_HTML)
    assert isinstance(result, list)
    assert len(result) == 2


def test_extract_pdf_links_contains_name_and_url():
    result = extract_pdf_links(FIXTURE_HTML)
    for item in result:
        assert "name" in item
        assert "url" in item
        assert "LawGetFile" in item["url"]


def test_extract_pdf_links_uses_absolute_url():
    result = extract_pdf_links(FIXTURE_HTML)
    for item in result:
        assert item["url"].startswith("https://"), f"url not absolute: {item['url']}"


def test_extract_pdf_links_captures_table_names():
    result = extract_pdf_links(FIXTURE_HTML)
    names = [r["name"] for r in result]
    assert any("附表一" in n for n in names)
    assert any("附表二" in n for n in names)


def test_extract_pdf_links_no_links_returns_empty():
    result = extract_pdf_links(FIXTURE_HTML_NO_PDFS)
    assert result == []


# ── parse_pdf_table ──────────────────────────────────────────────────────────

def test_parse_pdf_table_returns_list_of_rows():
    mock_page = MagicMock()
    mock_page.extract_tables.return_value = [
        [["污染物", "限值(mg/L)"], ["氟化物(F-)", "15"], ["氨氮(NH3-N)", "10"]]
    ]
    with patch("pdf_table_parser.pdfplumber.open") as mock_open:
        mock_pdf = MagicMock()
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)
        mock_pdf.pages = [mock_page]
        mock_open.return_value = mock_pdf
        rows = parse_pdf_table(b"%PDF-1.4 fake")
    assert isinstance(rows, list)
    assert len(rows) == 3


def test_parse_pdf_table_falls_back_to_text_when_no_tables():
    mock_page = MagicMock()
    mock_page.extract_tables.return_value = []
    mock_page.extract_text.return_value = "氟化物(F-) 15 mg/L\n氨氮 10 mg/L"
    with patch("pdf_table_parser.pdfplumber.open") as mock_open:
        mock_pdf = MagicMock()
        mock_pdf.__enter__ = MagicMock(return_value=mock_pdf)
        mock_pdf.__exit__ = MagicMock(return_value=False)
        mock_pdf.pages = [mock_page]
        mock_open.return_value = mock_pdf
        rows = parse_pdf_table(b"%PDF-1.4 fake")
    assert len(rows) == 2
    assert rows[0] == ["氟化物(F-) 15 mg/L"]


# ── table_rows_to_chunks ─────────────────────────────────────────────────────

SAMPLE_ROWS = [
    ["污染物", "限值(mg/L)"],
    ["氟化物(F-)", "15"],
    ["氨氮(NH3-N)", "10"],
]


def test_table_rows_to_chunks_one_chunk_per_table():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    assert len(chunks) == 1  # one chunk for the whole table


def test_table_rows_to_chunks_text_contains_all_pollutants():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    text = chunks[0]["text"]
    assert "氟化物" in text and "15" in text
    assert "氨氮" in text and "10" in text


def test_table_rows_to_chunks_text_includes_table_name():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    for c in chunks:
        assert "附表一" in c["text"]


def test_table_rows_to_chunks_has_required_keys():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    keys = {"text", "law_name", "article_no", "domain", "source", "category"}
    for c in chunks:
        assert keys.issubset(c.keys()), f"missing keys: {c}"


def test_table_rows_to_chunks_category_is_attachment_table():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    for c in chunks:
        assert c["category"] == "attachment_table"


def test_table_rows_to_chunks_domain_set_correctly():
    chunks = table_rows_to_chunks(SAMPLE_ROWS, "附表一", "effluent_standards", "放流水標準", "廢水")
    assert all(c["domain"] == "廢水" for c in chunks)


def test_table_rows_to_chunks_empty_rows_returns_empty():
    chunks = table_rows_to_chunks([], "附表一", "effluent_standards", "放流水標準", "廢水")
    assert chunks == []


def test_table_rows_to_chunks_skips_all_empty_rows():
    rows = [["污染物", "限值"], [None, None], ["氟化物", "15"]]
    chunks = table_rows_to_chunks(rows, "附表一", "effluent_standards", "放流水標準", "廢水")
    assert len(chunks) == 1


# ── scrape_pdf_attachments ───────────────────────────────────────────────────

LAW = {
    "slug": "effluent_standards",
    "name": "放流水標準",
    "url": "https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=O0040004",
    "domain": "廢水",
    "strip_tables": False,
}

FAKE_ROWS = [["污染物", "限值(mg/L)"], ["氟化物(F-)", "15"]]


def test_scrape_pdf_attachments_returns_chunks(tmp_path):
    with patch("pdf_table_parser.requests.get") as mock_get, \
         patch("pdf_table_parser.parse_pdf_table", return_value=FAKE_ROWS), \
         patch("pdf_table_parser.time.sleep"):
        mock_page_resp = MagicMock()
        mock_page_resp.raise_for_status.return_value = None
        mock_page_resp.text = FIXTURE_HTML
        mock_pdf_resp = MagicMock()
        mock_pdf_resp.raise_for_status.return_value = None
        mock_pdf_resp.content = b"%PDF-1.4 fake"
        mock_get.side_effect = [mock_page_resp, mock_pdf_resp, mock_page_resp, mock_pdf_resp]

        chunks = scrape_pdf_attachments(LAW, save_dir=tmp_path)
    assert len(chunks) >= 1
    assert all(c["source"] == "effluent_standards" for c in chunks)


def test_scrape_pdf_attachments_saves_checkpoint(tmp_path):
    with patch("pdf_table_parser.requests.get") as mock_get, \
         patch("pdf_table_parser.parse_pdf_table", return_value=FAKE_ROWS), \
         patch("pdf_table_parser.time.sleep"):
        mock_page_resp = MagicMock()
        mock_page_resp.raise_for_status.return_value = None
        mock_page_resp.text = FIXTURE_HTML
        mock_pdf_resp = MagicMock()
        mock_pdf_resp.raise_for_status.return_value = None
        mock_pdf_resp.content = b"%PDF-1.4 fake"
        mock_get.side_effect = [mock_page_resp, mock_pdf_resp, mock_page_resp, mock_pdf_resp]

        scrape_pdf_attachments(LAW, save_dir=tmp_path)
    checkpoints = list(tmp_path.glob("effluent_standards_pdf_*.json"))
    assert len(checkpoints) == 2, f"expected 2 checkpoint files, got {len(checkpoints)}"


def test_scrape_pdf_attachments_loads_from_checkpoint(tmp_path):
    import re as _re
    cached = [{"text": "附表一：cached data", "law_name": "放流水標準",
               "article_no": "附表一", "domain": "廢水",
               "source": "effluent_standards", "category": "attachment_table"}]
    # Pre-write checkpoints using the same slug formula as the production code
    link_names = [
        "附表一 晶圓製造及半導體製造業放流水水質項目及限值.PDF",
        "附表二 光電材料及元件製造業放流水水質項目及限值.PDF",
    ]
    for name in link_names:
        slug = _re.sub(r"[^\w]", "_", name)[:40]
        (tmp_path / f"effluent_standards_pdf_{slug}.json").write_text(
            json.dumps(cached, ensure_ascii=False), encoding="utf-8"
        )

    with patch("pdf_table_parser.requests.get") as mock_get:
        # Provide page response for the initial HTML fetch (needed to get link list)
        mock_page_resp = MagicMock()
        mock_page_resp.raise_for_status.return_value = None
        mock_page_resp.text = FIXTURE_HTML
        mock_get.return_value = mock_page_resp

        with patch("pdf_table_parser.parse_pdf_table") as mock_parse:
            result = scrape_pdf_attachments(LAW, save_dir=tmp_path)

    mock_parse.assert_not_called()
    assert len(result) >= 1


def test_scrape_pdf_attachments_no_pdfs_returns_empty():
    with patch("pdf_table_parser.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_resp.text = FIXTURE_HTML_NO_PDFS
        mock_get.return_value = mock_resp
        chunks = scrape_pdf_attachments(LAW)
    assert chunks == []


def test_scrape_pdf_attachments_skips_non_pdf_file(tmp_path):
    """If a linked file fails to parse as PDF, skip it and continue."""
    with patch("pdf_table_parser.requests.get") as mock_get, \
         patch("pdf_table_parser.parse_pdf_table") as mock_parse, \
         patch("pdf_table_parser.time.sleep"):
        mock_page_resp = MagicMock()
        mock_page_resp.raise_for_status.return_value = None
        mock_page_resp.text = FIXTURE_HTML   # 2 PDF links
        mock_pdf_resp = MagicMock()
        mock_pdf_resp.raise_for_status.return_value = None
        mock_pdf_resp.content = b"not a pdf"
        mock_get.side_effect = [mock_page_resp, mock_pdf_resp, mock_page_resp, mock_pdf_resp]
        # first call raises, second returns valid rows
        mock_parse.side_effect = [Exception("No /Root object"), FAKE_ROWS]

        chunks = scrape_pdf_attachments(LAW, save_dir=tmp_path)

    # one attachment failed, one succeeded → should still return chunks from the good one
    assert len(chunks) >= 1
