import json
import re
import time
from pathlib import Path
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup, NavigableString

_ARTICLE_HREF = re.compile(r"LawSingle\.aspx.*flno=", re.IGNORECASE)
_ATTACH_PATTERN = re.compile(r"附[表件].*$", re.DOTALL)
_WHITESPACE = re.compile(r"\s+")


def fetch_law(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.text


def parse_articles(html: str, slug: str, law_name: str, domain: str, strip_tables: bool = True) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    links = soup.find_all("a", href=_ARTICLE_HREF)
    results = []

    for link in links:
        article_no = link.get_text(strip=True)

        # laws.moj.gov.tw 結構：
        #   <div class="row">
        #     <div class="col-no"><a href="LawSingle.aspx?...&flno=N">第 N 條</a></div>
        #     <div class="col-data"><div class="law-article">...</div></div>
        #   </div>
        col_no = link.parent
        row = col_no.parent if col_no else None
        col_data = row.find("div", class_="col-data") if row else None

        if col_data:
            text = _WHITESPACE.sub(" ", col_data.get_text(separator=" ", strip=True))
        else:
            # fallback：收集 <a> 之後的 sibling 文字（fixture / 其他格式）
            parts = []
            for sibling in link.next_siblings:
                if getattr(sibling, "name", None) == "a" and _ARTICLE_HREF.search(
                    sibling.get("href", "")
                ):
                    break
                if isinstance(sibling, NavigableString):
                    parts.append(str(sibling))
                elif hasattr(sibling, "get_text"):
                    parts.append(sibling.get_text(separator=" "))
            text = _WHITESPACE.sub(" ", " ".join(parts)).strip()

        # skip deleted or empty articles
        if "（刪除）" in text or len(text) < 5:
            continue

        # strip attachment tables (skip for standards where table values are content)
        if strip_tables:
            text = _ATTACH_PATTERN.sub("", text).strip()
            if len(text) < 5:
                continue

        results.append(
            {
                "text": text,
                "law_name": law_name,
                "article_no": article_no,
                "domain": domain,
                "source": slug,
            }
        )

    return results


def scrape_all(laws: List[Dict], save_dir: Optional[Path] = None) -> List[Dict]:
    """爬取所有法規並回傳條文清單。

    save_dir 不為 None 時，每部法規爬完後寫 {slug}.json 至該目錄；
    若該檔案已存在則直接讀取，不重新爬取。
    """
    all_articles: List[Dict] = []
    for law in laws:
        slug = law["slug"]
        checkpoint = Path(save_dir) / f"{slug}.json" if save_dir is not None else None

        if checkpoint and checkpoint.exists():
            articles = json.loads(checkpoint.read_text(encoding="utf-8"))
        else:
            html = fetch_law(law["url"])
            strip_tables = law.get("strip_tables", True)
            articles = parse_articles(html, slug, law["name"], law["domain"], strip_tables=strip_tables)
            if checkpoint is not None:
                checkpoint.parent.mkdir(parents=True, exist_ok=True)
                checkpoint.write_text(
                    json.dumps(articles, ensure_ascii=False, indent=2), encoding="utf-8"
                )
            time.sleep(1)

        all_articles.extend(articles)
    return all_articles
