#!/usr/bin/env python3
"""
端對端驗證腳本：爬取 → 解析 → embedding → 寫入 ChromaDB

用法：
  python3 index_laws.py                          # 只跑第一部母法
  python3 index_laws.py --all                    # 全部母法
  python3 index_laws.py --standards              # 全部排放標準
  python3 index_laws.py --standards --with-tables  # 排放標準 + PDF 附表
  python3 index_laws.py --all --standards --with-tables  # 全部 + 附表
"""
import argparse
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

from law_registry import LAWS, STANDARDS, ALL_LAWS
from scraper import scrape_all
from rag_qa_agent import QAAgent

SCRAPE_CACHE = Path(__file__).parent / "scrape_cache"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="索引全部母法（預設只跑第一部）")
    parser.add_argument("--standards", action="store_true", help="索引排放標準子法")
    parser.add_argument("--with-tables", action="store_true", help="同時爬取 PDF 附表（排放標準數值）")
    parser.add_argument("--rebuild", action="store_true", help="清除並重建向量索引")
    args = parser.parse_args()

    if args.standards and args.all:
        laws = ALL_LAWS
    elif args.standards:
        laws = STANDARDS
    elif args.all:
        laws = LAWS
    else:
        laws = LAWS[:1]
    print(f"\n目標法規：{[l['name'] for l in laws]}\n")

    print("Step 1：爬取條文（有快取則直接讀取）...")
    articles = scrape_all(laws, save_dir=SCRAPE_CACHE)
    print(f"共擷取 {len(articles)} 條條文\n")

    if args.with_tables:
        from pdf_table_parser import scrape_pdf_attachments
        print("Step 1b：爬取 PDF 附表（有快取則直接讀取）...")
        table_laws = [l for l in laws if not l.get("strip_tables", True)]
        table_chunks = []
        for law in table_laws:
            chunks = scrape_pdf_attachments(law, save_dir=SCRAPE_CACHE)
            if chunks:
                print(f"  {law['name']}：{len(chunks)} 個附表 chunk")
                table_chunks.extend(chunks)
        articles.extend(table_chunks)
        print(f"附表共 {len(table_chunks)} 個 chunk，合計 {len(articles)} 筆\n")

    print("Step 2：載入 embedding 模型並寫入 ChromaDB（首次較慢）...")
    agent = QAAgent(collection_name="env_law", rebuild=args.rebuild)
    agent.retriever.index_laws(articles)
    print(f"\n索引完成，collection 共 {agent.retriever.collection.count()} 個片段\n")

    print("Step 3：驗證查詢...")
    results = agent.retriever.search("排放標準", top_k=3, domain="廢水")
    if results:
        print("查詢「排放標準」（廢水領域）前 3 筆：")
        for source, text in results:
            print(f"\n  [{source}]\n  {text[:120]}...")
    else:
        print("⚠️  查無結果，請檢查索引是否成功")

if __name__ == "__main__":
    main()
