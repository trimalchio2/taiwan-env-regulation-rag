# Taiwan Environmental Regulation RAG System

Semantic search and Q&A assistant for Taiwan's environmental regulations, built with BGE-M3 embeddings and ChromaDB.

## Knowledge Base

51 statutes, 1,536 chunks (article text + PDF emission-limit tables), across 9 domains:

| Domain | Statutes |
|--------|----------|
| Air emissions | 20 |
| Wastewater | 9 |
| Waste disposal | 8 |
| Reclaimed water | 6 |
| Soil & groundwater | 4 |
| Toxic chemicals | 1 |
| Noise | 1 |
| Environmental impact assessment | 1 |
| General | 1 |

Source: [National Regulations Database](https://law.moj.gov.tw)

## Embedding Space

UMAP projection to 2D with KMeans clustering (15 clusters), showing the semantic structure of the knowledge base:

![Embedding Space](viz_env_law_1536_5kw_15clusters.png)

| Cluster | Theme | Representative keywords (zh) |
|---------|-------|-------------------------------|
| 1  | Penalty clauses | 違反、處新、處罰、改善、屆期 |
| 2  | Attachment table values (emission limits) | 需氧量、建造、中華民國、完成、毫克 |
| 3  | Soil & groundwater remediation | 污染、場址、地下水、整治、控制 |
| 4  | Regulatory authority jurisdiction | 直轄、市政府、所稱、保護署、行政院 |
| 5  | Wastewater & sewerage | 污水、下水道、水量、地下水、稀釋 |
| 6  | Waste removal & incineration | 清除、廢棄物、一般、焚化、處理 |
| 7  | Enforcement rules & supplementary provisions | 自發布、施行、本標準、本細則、本準則 |
| 8  | Mobile sources (vehicle inspection) | 汽車、檢驗、地點、污染物、空氣 |
| 9  | Climate change & greenhouse gases | 溫室、氣體、標章、減量、輸入 |
| 10 | Stationary air pollution sources | 燃料、操作、許可證、公私、固定 |
| 11 | Toxic chemical management | 化學物質、毒性、登錄、危害 |
| 12 | General definition clauses | 簡稱、準依、本標、本辦、法依 |
| 13 | VOC & coating industry | 揮發性有機物、塗裝、本標準 |
| 14 | Basic Environment Act / sustainable development | 發展、中央政府、糾紛、永續、建立 |
| 15 | Reclaimed water | 再生水、開發案、下水道、系統 |

## Architecture

```
scraper.py          Scrapes article text from law.moj.gov.tw
pdf_table_parser.py Parses PDF emission-limit tables
law_registry.py     Registry of 51 statutes (slug / URL / domain)
index_laws.py       Embeds articles and tables into ChromaDB
rag_qa_agent.py     Semantic search + prompt generation
viz_embedding.py    Embedding space visualization
```

Embedding model: [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) (1024-dim, multilingual)  
Vector store: ChromaDB (cosine similarity)

## Installation

```bash
pip install -r requirements.txt
```

## Build the Knowledge Base

```bash
# Scrape articles + PDF tables and index into ChromaDB (first run takes ~10–20 min)
python3 index_laws.py --all --standards --with-tables

# Rebuild index from scratch
python3 index_laws.py --all --standards --with-tables --rebuild
```

## Query

```bash
# Semantic search — returns relevant article chunks
python3 rag_qa_agent.py -c env_law -q "ammonia nitrogen discharge standard"

# Filter by domain
python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --domain 廢水

# Generate a prompt (paste into Claude.ai for a full answer)
python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --ask --domain 廢水

# Interactive mode
python3 rag_qa_agent.py -c env_law --interactive
```

> **Note:** The Q&A layer uses a prompt-export approach — it assembles the retrieved context and question, then outputs the prompt for the user to paste into an LLM (e.g. Claude.ai). It does not call an LLM API directly.

## Visualize Embedding Space

```bash
# Plot chunk distribution
python3 viz_embedding.py -c env_law

# Plot with cluster labels
python3 viz_embedding.py -c env_law --cluster 15 --output embedding.png
```

## Tests

```bash
pytest tests/
```

## License

MIT
