# 台灣環保法規 RAG 查詢系統

以語意搜尋為核心，對台灣環保法規進行條文查詢與問答輔助。

## 知識庫涵蓋範圍

51 部法規，1,536 個 chunks（條文 + PDF 附表數值），涵蓋 9 個領域：

| 領域 | 法規數 |
|------|--------|
| 廢氣 | 20 |
| 廢水 | 9 |
| 廢棄物 | 8 |
| 再生水 | 6 |
| 土壤 | 4 |
| 毒化物 | 1 |
| 噪音 | 1 |
| 環評 | 1 |
| 通用 | 1 |

資料來源：[全國法規資料庫](https://law.moj.gov.tw)

## Embedding 空間分布

以 UMAP 降維至 2D，KMeans 分為 15 群，可看出知識庫的語意結構：

![Embedding Space](viz_env_law_1536_5kw_15clusters.png)

## 系統架構

```
scraper.py          爬取 law.moj.gov.tw 條文文字
pdf_table_parser.py 解析 PDF 附表數值（排放標準）
law_registry.py     51 部法規的 slug / URL / domain 清單
index_laws.py       將條文與附表寫入 ChromaDB
rag_qa_agent.py     語意搜尋 + prompt 生成
viz_embedding.py    Embedding 空間視覺化
```

Embedding 模型：[BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3)（1024-dim，繁中優化）
向量資料庫：ChromaDB（cosine similarity）

## 安裝

```bash
pip install -r requirements.txt
```

## 建立知識庫

```bash
# 爬取條文 + PDF 附表並寫入 ChromaDB（首次需約 10–20 分鐘）
python3 index_laws.py --all --standards --with-tables

# 重建索引
python3 index_laws.py --all --standards --with-tables --rebuild
```

## 查詢

```bash
# 語意搜尋，回傳相關條文片段
python3 rag_qa_agent.py -c env_law -q "氨氮排放標準"

# 指定領域
python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --domain 廢水

# 產生 prompt（貼到 Claude.ai 取得完整回答）
python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --ask --domain 廢水

# 互動模式
python3 rag_qa_agent.py -c env_law --interactive
```

> **注意**：本系統的問答層採 prompt 導出模式，將組好的 context + 問題輸出供使用者貼到 LLM（如 Claude.ai），不直接呼叫 LLM API。

## 視覺化 Embedding 空間

```bash
# 只看 chunk 分布
python3 viz_embedding.py -c env_law

# 自動分群並標示代表詞彙
python3 viz_embedding.py -c env_law --cluster 15 --output embedding.png
```

## 執行測試

```bash
pytest tests/
```

## License

MIT
