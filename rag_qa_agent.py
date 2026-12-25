#!/usr/bin/env python3
"""
Taiwan Environmental Regulation RAG — semantic search and Q&A prompt generator.

Embedding model: BAAI/bge-m3 (1024-dim dense, multilingual)
Vector store:    ChromaDB (cosine similarity)

─────────────────────────────────────────────
Usage
─────────────────────────────────────────────
  # Semantic search — returns relevant article chunks
  python3 rag_qa_agent.py -c env_law -q "氨氮排放標準"

  # Filter by domain (廢水 / 廢氣 / 廢棄物 / 土壤)
  python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --domain 廢水

  # Generate a prompt (paste into Claude.ai for a full answer)
  python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --ask --domain 廢水

  # Two-round iterative search (refines results using the first answer)
  python3 rag_qa_agent.py -c env_law -q "氨氮排放標準" --ask --rounds 2 --domain 廢水

  # Interactive mode
  python3 rag_qa_agent.py -c env_law --interactive

─────────────────────────────────────────────
Build the index (run index_laws.py first)
─────────────────────────────────────────────
  python3 index_laws.py --all --standards --with-tables

─────────────────────────────────────────────
Note
─────────────────────────────────────────────
  The Q&A layer uses a prompt-export approach: it assembles the retrieved
  context and question, then outputs the prompt for the user to paste into
  an LLM (e.g. Claude.ai). It does not call an LLM API directly.
"""

import argparse
import hashlib
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple

try:
    from sentence_transformers import SentenceTransformer
    import chromadb
except ImportError:
    print("請安裝：pip install sentence-transformers chromadb")
    exit(1)

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())

BASE_DIR = Path(__file__).parent     # 
QUERIES_DIR = BASE_DIR / "queries"
CHROMA_DIR = BASE_DIR / "chroma_db"


# ---------------------------------------------------------------------------
# 切片
# ---------------------------------------------------------------------------

class TranscriptChunker:
    """將文字稿按長度 + 重疊切成片段，放在 transcripts/ 目錄下"""

    def __init__(self, chunk_size: int = 500, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_file(self, file: Path) -> List[Dict]:
        content = file.read_text(encoding="utf-8").strip()
        source = file.stem
        chunks = []

        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()] # 以 \n\n（空一行）為段落邊界切割
        current: List[str] = []
        current_len = 0

        for para in paragraphs:
            if current and current_len + len(para) > self.chunk_size:   # 累積段落直到超過 chunk_size（500字）才切一個 chunk
                text = "\n\n".join(current)
                if len(text) >= 50:
                    chunks.append({
                        "text": text,
                        "source": source,
                        "category": "transcript",
                        "id": f"{source}_{len(chunks)}"
                    })
                # 帶入最後一個段落作為 overlap
                current = current[-1:]
                current_len = len(current[0])

            current.append(para)
            current_len += len(para)

        if current:
            text = "\n\n".join(current)
            if len(text) >= 50:
                chunks.append({
                    "text": text,
                    "source": source,
                    "category": "transcript",
                    "id": f"{source}_{len(chunks)}"
                })

        return chunks



# ---------------------------------------------------------------------------
# 法條切片
# ---------------------------------------------------------------------------

class LawChunker:
    """以條文為單位切片，每條獨立成一個 chunk。"""

    def chunk(self, articles: List[Dict]) -> List[Dict]:
        return [
            {**a, "id": f"{a['source']}_{i}", "category": a.get("category", "law")}
            for i, a in enumerate(articles)
        ]


# ---------------------------------------------------------------------------
# 向量檢索
# ---------------------------------------------------------------------------

class RAGRetriever:
    """向量語意搜尋，取代原本的關鍵字搜尋"""

    EMBED_MODEL = "BAAI/bge-m3"  # 支援繁體中文BAAI/bge-m3 支援中英文混合，適合此知識庫

    def __init__(self, collection_name: str, rebuild: bool = False):
        logger.info("載入 Embedding 模型...")
        self.collection_name = collection_name
        self.model = SentenceTransformer(self.EMBED_MODEL, device="cpu")
        self.client = chromadb.PersistentClient(path=str(CHROMA_DIR))

        existing = [c.name for c in self.client.list_collections()]

        if rebuild and self.collection_name in existing:
            self.client.delete_collection(self.collection_name)
            existing = []
            logger.info("索引已清除")

        # 利用cosine similarity 尋找相似度
        if self.collection_name not in existing:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        else:
            self.collection = self.client.get_collection(self.collection_name)
            logger.info(f"載入現有索引（{self.collection_name}），共 {self.collection.count()} 個片段")

    def _get_indexed_sources(self) -> Dict[str, str]:
        """回傳 {source: hash} 的映射"""
        if self.collection.count() == 0:
            return {}
        results = self.collection.get(include=["metadatas"])
        seen: Dict[str, str] = {}
        for m in results["metadatas"]:
            source = m["source"]
            if source not in seen:
                seen[source] = m.get("hash", "")
        return seen

    # 受單一檔案或資料夾，對每個檔案算 MD5 hash
    def index_path(self, path: Path):
        """索引單一檔案或資料夾第一層，跳過內容未變更的檔案"""
        if path.is_file():
            files = [path] if path.suffix in (".txt", ".md") else []
        elif path.is_dir():
            files = [f for f in path.iterdir() if f.is_file() and f.suffix in (".txt", ".md")]
        else:
            logger.error(f"路徑不存在：{path}")
            return

        if not files:
            logger.warning("找不到 .txt 或 .md 檔案")
            return

        indexed = self._get_indexed_sources()   
        chunker = TranscriptChunker()               # 只有在生成特徵空間才需要Chunk
        new_count = skip_count = update_count = 0

        for f in sorted(files):
            content = f.read_text(encoding="utf-8")
            file_hash = hashlib.md5(content.encode()).hexdigest()
            source = f.stem

            if indexed.get(source) == file_hash:       
                logger.info(f"跳過（未變更）：{f.name}")
                skip_count += 1
                continue

            if source in indexed:
                existing_ids = self.collection.get(where={"source": source})["ids"]
                if existing_ids:
                    self.collection.delete(ids=existing_ids)
                logger.info(f"更新：{f.name}")
                update_count += 1
            else:
                logger.info(f"新增：{f.name}")
                new_count += 1

            chunks = chunker.chunk_file(f)
            if not chunks:
                continue

            texts = [c["text"] for c in chunks]
            ids = [c["id"] for c in chunks]
            metadatas = [{"source": c["source"], "category": c["category"], "hash": file_hash} for c in chunks]

            # return_sparse參數：輸出 token 權重字典, return_colbert_vecs: 輸出每個 token 的向量
            embeddings = self.model.encode(texts, batch_size=4, show_progress_bar=False).tolist()
            self.collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

        logger.info(f"完成：新增 {new_count}，更新 {update_count}，跳過 {skip_count} 個檔案")

    def index_laws(self, articles: List[Dict]) -> None:
        """將條文清單切片後 embed 並寫入 ChromaDB。已索引的 source 自動跳過。"""
        chunker = LawChunker()
        chunks = chunker.chunk(articles)
        if not chunks:
            return

        indexed = self._get_indexed_sources()
        to_add = [c for c in chunks if c["source"] not in indexed]
        if not to_add:
            logger.info("所有條文已索引，跳過")
            return

        texts = [c["text"] for c in to_add]
        ids = [c["id"] for c in to_add]
        metadatas = [
            {
                "source": c["source"],
                "law_name": c["law_name"],
                "article_no": c["article_no"],
                "domain": c["domain"],
                "category": c["category"],
                "hash": "",
            }
            for c in to_add
        ]
        embeddings = self.model.encode(texts, batch_size=4, show_progress_bar=True).tolist()
        self.collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        logger.info(f"已索引 {len(to_add)} 個條文片段")

    def search(self, query: str, top_k: int = 5, domain: Optional[str] = None) -> List[Tuple[str, str]]:
        """回傳 [(來源文章名, 片段文字)]。domain 有值時只搜該領域，否則搜全部法條。"""
        count = self.collection.count()
        if count == 0:
            return []
        query_embedding = self.model.encode(query).tolist()
        where = {"domain": domain} if domain else {"category": "law"}
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, count),
            where=where,
        )
        def _citation(meta: dict) -> str:
            law = meta.get("law_name", "")
            art = meta.get("article_no", "")
            return f"{law} {art}".strip() if law else meta["source"]

        return [
            (_citation(results["metadatas"][0][i]), results["documents"][0][i])
            for i in range(len(results["documents"][0]))
        ]


# ---------------------------------------------------------------------------
# 問答代理
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """你是一個 LLM 知識庫的問答助理，基於知識庫中的文章回答問題。

回答規則：
1. 主要基於提供的知識庫片段回答，不要憑空捏造
2. 如果片段中有相關內容，明確引用（使用 [[文章名]] 格式）
3. 如果問題超出知識庫範圍，明確說明並提供已知部分
4. 使用繁體中文回答
5. 結構清晰，重點突出
6. 回答最後附上「相關文章」列表"""


def _read_multiline(prompt_text: str) -> str:
    """讀取多行輸入，連續兩次空行結束"""
    print(prompt_text)
    lines = []
    consecutive_empty = 0
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            consecutive_empty += 1
            if consecutive_empty >= 2:
                break
            lines.append(line)
        else:
            consecutive_empty = 0
            lines.append(line)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


class QAAgent:

    def __init__(self, collection_name: str, rebuild: bool = False):
        self.retriever = RAGRetriever(collection_name=collection_name, rebuild=rebuild)

    def search_only(self, question: str, top_k: int = 5, domain: Optional[str] = None) -> str:
        """只做向量檢索，回傳格式化片段"""
        retrieved = self.retriever.search(question, top_k=top_k, domain=domain)
        if not retrieved:
            return "（知識庫中找不到相關片段）"
        parts = [f"[{i+1}] {name}\n{chunk}" for i, (name, chunk) in enumerate(retrieved)]
        return "\n\n".join(parts)

    def _build_prompt(self, question: str, retrieved: List[Tuple[str, str]]) -> str:
        if not retrieved:
            context = "（知識庫中找不到相關片段）"
        else:
            context_parts = [f"=== {name} ===\n{chunk}" for name, chunk in retrieved]
            context = "\n\n".join(context_parts)
        return f"""{_SYSTEM_PROMPT}

知識庫片段：

{context}

---

問題：{question}"""

    def generate_prompt(self, question: str, domain: Optional[str] = None) -> str:
        retrieved = self.retriever.search(question, top_k=5, domain=domain)
        return self._build_prompt(question, retrieved)

    def ask(self, question: str, domain: Optional[str] = None) -> str:
        """單輪問答：產生 prompt → 等使用者貼回 AI 回答"""
        prompt = self.generate_prompt(question, domain=domain)

        print("\n" + "=" * 60)
        print("請複製以下內容到 Claude.ai：")
        print("=" * 60)
        print(prompt)
        print("=" * 60 + "\n")

        return _read_multiline("取得回答後貼回這裡（連按兩次 Enter 結束）：")

    def ask_iterative(self, question: str, domain: Optional[str] = None) -> Tuple[str, str]:
        """兩輪迭代問答。

        第一輪：以原始問題搜尋 top-5 chunk。
        第二輪：以「問題 + 第一輪回答」重新搜尋，去除第一輪已出現的 chunk，
                再補回第一輪前 2 個以保持連貫，組成新 prompt。

        回傳 (第一輪回答, 第二輪回答)。

        調整方式：
          - 第二輪補回第一輪的數量：修改下方 retrieved_r1[:2] 的數字（0 = 完全不補）
          - top-k 數量：修改 self.retriever.search(..., top_k=5) 的數字
        """
        # --- 第一輪 ---
        print("\n" + "=" * 60)
        print("【第 1 輪】以原始問題搜尋")
        print("=" * 60)

        retrieved_r1 = self.retriever.search(question, top_k=5, domain=domain)
        print(self._build_prompt(question, retrieved_r1))
        print("=" * 60 + "\n")

        answer_r1 = _read_multiline("第 1 輪回答（貼回後連按兩次 Enter）：")
        if not answer_r1:
            return answer_r1, ""

        # --- 第二輪 ---
        print("\n" + "=" * 60)
        print("【第 2 輪】以第一輪回答精煉搜尋")
        print("=" * 60)

        query_r2 = f"{question}\n{answer_r1}"
        retrieved_r2 = self.retriever.search(query_r2, top_k=5, domain=domain)

        seen_chunks = {chunk for _, chunk in retrieved_r1}
        new_chunks = [(name, chunk) for name, chunk in retrieved_r2 if chunk not in seen_chunks]

        if not new_chunks:
            print("（第二輪未找到新片段，沿用第一輪結果）\n")
            return answer_r1, ""

        combined = new_chunks + retrieved_r1[:2]
        print(self._build_prompt(question, combined))
        print("=" * 60 + "\n")

        answer_r2 = _read_multiline("第 2 輪回答（貼回後連按兩次 Enter）：")
        return answer_r1, answer_r2

    def save_qa(self, question: str, answer: str, save_dir: Optional[Path] = None,
                round1_answer: str = ""):
        if save_dir is None:
            today = datetime.now().strftime("%Y-%m")
            save_dir = QUERIES_DIR / today

        save_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        short_q = question[:30].replace("/", "-").replace("\\", "-")
        filename = f"{timestamp}_{short_q}.md"

        rounds_section = ""
        if round1_answer:
            rounds_section = f"\n## 第一輪回答\n{round1_answer}\n\n## 第二輪回答（精煉）\n{answer}\n"
        else:
            rounds_section = f"\n## 回答\n{answer}\n"

        content = f"""# {question}

**日期**：{datetime.now().strftime("%Y-%m-%d %H:%M")}

## 問題
{question}
{rounds_section}
---
*由 rag_qa_agent.py 生成*
"""
        output_path = save_dir / filename
        output_path.write_text(content, encoding="utf-8")
        logger.info(f"問答已保存：{output_path}")
        return output_path

    def interactive_mode(self):
        print("=== LLM 知識庫 RAG 問答代理 ===")
        print(f"索引片段數：{self.retriever.collection.count()}")
        print("指令前綴：--ask 單輪問答 | --ask2 兩輪迭代問答 | quit 退出\n")

        while True:
            try:
                raw = input("問題：").strip()
            except (KeyboardInterrupt, EOFError):
                print("\n再見！")
                break

            if not raw:
                continue
            if raw.lower() == "quit":
                print("再見！")
                break

            if raw.startswith("--ask2 "):
                question = raw[7:].strip()
                answer_r1, answer_r2 = self.ask_iterative(question)
                final = answer_r2 or answer_r1
                if final:
                    print(f"\n最終回答：\n{final}\n")
                    save = input("保存此問答？(y/n) ").strip().lower()
                    if save == "y":
                        path = self.save_qa(question, final, round1_answer=answer_r1 if answer_r2 else "")
                        print(f"已保存到：{path}\n")
            elif raw.startswith("--ask "):
                question = raw[6:].strip()
                result = self.ask(question)
                if result:
                    print(f"\n回答：\n{result}\n")
                    save = input("保存此問答？(y/n) ").strip().lower()
                    if save == "y":
                        path = self.save_qa(question, result)
                        print(f"已保存到：{path}\n")
            else:
                result = self.search_only(raw)
                print(f"\n{result}\n")

            print("-" * 60)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )
    parser = argparse.ArgumentParser(description="LLM 知識庫 RAG 問答代理")
    parser.add_argument("--collection", "-c", type=str, required=True, help="指定使用的向量資料庫名稱")
    parser.add_argument("--index", type=str, help="索引單一檔案或資料夾路徑")
    parser.add_argument("--question", "-q", type=str, help="查詢知識庫（預設只回傳片段）")
    parser.add_argument("--ask", action="store_true", help="單輪問答（需搭配 -q）")
    parser.add_argument("--rounds", type=int, default=1, choices=[1, 2],
                        help="問答輪數：1 單輪（預設）、2 兩輪迭代")
    parser.add_argument("--interactive", "-i", action="store_true", help="互動模式")
    parser.add_argument("--rebuild", action="store_true", help="清除並重建向量索引")
    parser.add_argument("--save", type=str, help="保存問答的目錄路徑（需搭配 --ask）")
    parser.add_argument("--domain", choices=["廢水", "廢氣", "廢棄物", "土壤"],
                        help="過濾查詢領域（預設全領域搜尋）")
    args = parser.parse_args()

    if not any([args.index, args.question, args.interactive, args.rebuild]):
        parser.print_help()
        return

    agent = QAAgent(collection_name=args.collection, rebuild=args.rebuild)

    if args.index:
        agent.retriever.index_path(Path(args.index))

    if args.interactive:
        agent.interactive_mode()
    elif args.question:
        if args.ask:
            if args.rounds == 2:
                answer_r1, answer_r2 = agent.ask_iterative(args.question, domain=args.domain)
                final = answer_r2 or answer_r1
                if final:
                    print(f"\n最終回答：\n{final}")
                if args.save and final:
                    agent.save_qa(args.question, final, Path(args.save),
                                  round1_answer=answer_r1 if answer_r2 else "")
            else:
                result = agent.ask(args.question, domain=args.domain)
                if result:
                    print(f"\n回答：\n{result}")
                if args.save and result:
                    agent.save_qa(args.question, result, Path(args.save))
        else:
            result = agent.search_only(args.question, domain=getattr(args, "domain", None))
            print(f"\n{result}")


if __name__ == "__main__":
    main()
