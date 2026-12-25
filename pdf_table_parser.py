import io
import json
import logging
import re
import time
from pathlib import Path
from typing import Dict, List, Optional

import pdfplumber
import requests
from bs4 import BeautifulSoup

_PDF_LINK_RE = re.compile(r"LawGetFile\.ashx\?FileId=\d+", re.IGNORECASE)
_BASE_URL = "https://law.moj.gov.tw/LawClass/"

_ZH_DIGIT_MAP = str.maketrans("〇零一壹ㄧ二貳三參四肆五伍六陸七柒八捌九玖．", "001112233445566778899.")


_CN_NUMERAL_CHARS = "〇零一壹ㄧ二貳三參四肆五伍六陸七柒八捌九玖十拾百佰千仟．"
_CN_NUMERAL_RE = re.compile(
    r"(?<=[" + _CN_NUMERAL_CHARS + r"]) (?=[" + _CN_NUMERAL_CHARS + r"])"
)


def convert_chinese_digits(text: str) -> str:
    """Convert Chinese numeral characters to Arabic, handling both digit-substitution
    (一五 → 15) and positional notation (三十八 → 38, 一百一十三 → 113).

    Pre-pass: collapse spaces between consecutive Chinese numeral chars (PDF column-break artifact).
    Pass 1: character map (digits + decimal point).
    Pass 2: resolve 十/百/千 position-value tokens left after pass 1.
    """
    # Pre-pass — collapse spaces within Chinese numeral spans
    text = _CN_NUMERAL_RE.sub("", text)

    # Pass 1 — character-by-character substitution
    text = text.translate(_ZH_DIGIT_MAP)

    # Pass 2 — resolve positional tokens (十/百/千) now surrounded by ASCII digits
    # D十D → D*10+D   e.g. 3十8 → 38
    text = re.sub(r"(\d)十(\d)", lambda m: str(int(m.group(1)) * 10 + int(m.group(2))), text)
    # D十 (no following digit) → D*10   e.g. 2十 → 20
    text = re.sub(r"(\d)十(?!\d)", lambda m: str(int(m.group(1)) * 10), text)
    # 十D (no preceding digit) → 10+D   e.g. 十2 → 12
    text = re.sub(r"(?<!\d)十(\d)", lambda m: str(10 + int(m.group(1))), text)
    # bare 十 → 10
    text = re.sub(r"(?<!\d)十(?!\d)", "10", text)

    # D百D* → D*100 + rest   e.g. 1百13 → 113, 1百 → 100
    text = re.sub(
        r"(\d+)百(\d*)",
        lambda m: str(int(m.group(1)) * 100 + (int(m.group(2)) if m.group(2) else 0)),
        text,
    )
    text = re.sub(r"(?<!\d)百", "100", text)

    # D千D* → D*1000 + rest   e.g. 1千5百 → already 1千500 → 1500
    text = re.sub(
        r"(\d+)千(\d*)",
        lambda m: str(int(m.group(1)) * 1000 + (int(m.group(2)) if m.group(2) else 0)),
        text,
    )
    text = re.sub(r"(?<!\d)千", "1000", text)

    return text


def extract_pdf_links(html: str) -> List[Dict]:
    """Extract PDF attachment links from law page HTML."""
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for a in soup.find_all("a", href=_PDF_LINK_RE):
        href = a["href"]
        if not href.startswith("http"):
            href = _BASE_URL + href
        results.append({"name": a.get_text(strip=True), "url": href})
    return results


def download_pdf(url: str) -> bytes:
    """Download PDF bytes from URL."""
    resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    resp.raise_for_status()
    return resp.content


def parse_pdf_table(pdf_bytes: bytes) -> List[List[Optional[str]]]:
    """Extract all table rows from PDF bytes.

    Uses pdfplumber table detection; falls back to line-by-line text if no
    structured tables are found.
    """
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        all_rows: List[List[Optional[str]]] = []
        for page in pdf.pages:
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    all_rows.extend(table)
            else:
                text = page.extract_text() or ""
                for line in text.splitlines():
                    if line.strip():
                        all_rows.append([line.strip()])
    return all_rows


def table_rows_to_chunks(
    rows: List[List[Optional[str]]],
    table_name: str,
    slug: str,
    law_name: str,
    domain: str,
) -> List[Dict]:
    """Convert all table rows into one chunk per table (Plan B).

    Format: {table_name}：{val1_col0} {val1_col1}、{val2_col0} {val2_col1}、...
    Header row is used as context but not emitted as a separate line.
    """
    if not rows:
        return []

    header = [str(c or "").strip() for c in rows[0]]
    entries = []

    for row in rows[1:]:
        cells = [str(c or "").strip() for c in row]
        if not any(cells):
            continue
        # Join non-empty cells within the row (e.g. "氟化物(F-) 15")
        entry = " ".join(convert_chinese_digits(v.replace("\n", " ").strip()) for v in cells if v)
        if entry:
            entries.append(entry)

    if not entries:
        return []

    # Include header hint when it adds unit context (e.g. "限值(mg/L)")
    unit_hint = "、".join(h for h in header if h and h not in ("污染物", "污染物項目", "項目"))
    prefix = f"{table_name}（{unit_hint}）：" if unit_hint else f"{table_name}："
    text = prefix + "、".join(entries)

    return [{
        "text": text,
        "law_name": law_name,
        "article_no": table_name,
        "domain": domain,
        "source": slug,
        "category": "attachment_table",
    }]


def scrape_pdf_attachments(
    law: Dict,
    save_dir: Optional[Path] = None,
) -> List[Dict]:
    """Fetch law page, find PDF attachment links, parse tables, return chunks.

    Checkpoints each attachment as {slug}_pdf_{table_slug}.json in save_dir.
    """
    slug = law["slug"]

    resp = requests.get(law["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    resp.raise_for_status()
    pdf_links = extract_pdf_links(resp.text)

    if not pdf_links:
        return []

    all_chunks: List[Dict] = []
    for link in pdf_links:
        table_name = link["name"]
        table_slug = re.sub(r"[^\w]", "_", table_name)[:40]
        checkpoint = Path(save_dir) / f"{slug}_pdf_{table_slug}.json" if save_dir else None

        if checkpoint and checkpoint.exists():
            chunks = json.loads(checkpoint.read_text(encoding="utf-8"))
        else:
            pdf_bytes = download_pdf(link["url"])
            try:
                rows = parse_pdf_table(pdf_bytes)
            except Exception as exc:
                logging.warning("跳過非 PDF 附表 %s：%s", table_name, exc)
                time.sleep(1)
                continue
            chunks = table_rows_to_chunks(rows, table_name, slug, law["name"], law["domain"])

            if checkpoint:
                checkpoint.parent.mkdir(parents=True, exist_ok=True)
                checkpoint.write_text(
                    json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            time.sleep(1)

        all_chunks.extend(chunks)

    return all_chunks
