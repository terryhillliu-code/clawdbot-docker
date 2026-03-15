#!/usr/bin/env python3
"""知识库搜索 - 支持关键词和向量搜索"""
import sys
import os
import sqlite3
import argparse
import requests

# ChromaDB 配置（复用 knowledge-library）
CHROMADB_DIR = "/root/downloads/knowledge-library/chromadb"
CHROMADB_COLLECTION = "knowledge_base"
EMBEDDING_API_KEY = "sk-70d377bd717b4f8abe405bff72427147"
EMBEDDING_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
EMBEDDING_MODEL = "text-embedding-v3"
EMBEDDING_DIMENSION = 1024


def get_embedding(texts):
    """调用 DashScope 获取文本 embedding"""
    resp = requests.post(
        f"{EMBEDDING_BASE_URL}/embeddings",
        headers={"Authorization": f"Bearer {EMBEDDING_API_KEY}", "Content-Type": "application/json"},
        json={"model": EMBEDDING_MODEL, "input": texts, "dimension": EMBEDDING_DIMENSION},
        timeout=30
    )
    resp.raise_for_status()
    data = resp.json()
    return [item["embedding"] for item in sorted(data["data"], key=lambda x: x["index"])]


def search_keyword(query: str, top_k: int = 5):
    """FTS5 全文搜索"""
    db_path = "/root/library/klib.db"

    if not os.path.exists(db_path):
        print(f"❌ 数据库不存在: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # 检查是否有 FTS5 表
    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type='table' AND name LIKE '%fts%'
    """)
    fts_tables = [row[0] for row in cursor.fetchall() if row[0] == "books_fts"]

    if not fts_tables:
        # 回退：直接在 books 表搜索
        print("⚠️ 未找到 FTS5 表，使用 LIKE 搜索...")
        cursor.execute("""
            SELECT title, file_path, category
            FROM books
            WHERE title LIKE ? OR category LIKE ?
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", top_k))
        rows = cursor.fetchall()

        results = []
        for row in rows:
            results.append({
                "title": row["title"],
                "chapter": "",
                "score": 1.0,
                "text": f"路径: {row['file_path']}\n分类: {row['category']}"
            })

        conn.close()
        return results

    # 使用 FTS5 搜索 - 只查询显式列名
    # FTS5 的 MATCH 需要用双引号包围查询词
    safe_query = f'"{query}"'
    cursor.execute("""
        SELECT title, author, toc, summary
        FROM books_fts
        WHERE books_fts MATCH ?
        ORDER BY rank
        LIMIT ?
    """, (safe_query, top_k))

    rows = cursor.fetchall()

    # 如果 FTS5 无结果，回退到 LIKE 搜索
    if not rows:
        cursor.execute("""
            SELECT title, author, toc, summary
            FROM books_fts
            WHERE title LIKE ? OR author LIKE ? OR toc LIKE ? OR summary LIKE ?
            LIMIT ?
        """, (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%", top_k))
        rows = cursor.fetchall()

    conn.close()

    results = []
    for row in rows:
        if row:  # 确保 row 不为空
            results.append({
                "title": row[0] if len(row) > 0 else "未知",
                "chapter": row[1] if len(row) > 1 else "",
                "score": 1.0,
                "text": f"作者: {row[1] if len(row) > 1 else ''}\n目录: {row[2] if row[2] else ''}\n摘要: {row[3] if row[3] else ''}"
            })

    return results if results else None


def search_vector(query: str, top_k: int = 5):
    """向量语义搜索"""
    import chromadb

    client = chromadb.PersistentClient(path=CHROMADB_DIR)

    try:
        collection = client.get_collection(CHROMADB_COLLECTION)
    except Exception as e:
        print(f"❌ ChromaDB 集合不存在: {CHROMADB_COLLECTION}")
        return []

    if collection.count() == 0:
        print("⚠️ ChromaDB 为空，请先向量化文档")
        return []

    # 获取 query 的 embedding
    query_embedding = get_embedding([query])[0]

    # 查询
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    items = []
    if results and results["documents"] and results["documents"][0]:
        for i, doc_text in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            distance = results["distances"][0][i] if results["distances"] else 0
            items.append({
                "title": meta.get("title", "未知"),
                "chapter": meta.get("chapter", ""),
                "score": round(1 - distance, 4),
                "text": doc_text
            })

    return items


def list_docs():
    """列出所有文档"""
    db_path = "/root/library/klib.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT book_id, title, category, file_type,
               vectorized, vector_chunks, created_at
        FROM books
        ORDER BY created_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    print(f"📚 文档列表 ({len(rows)} 个):\n")
    for row in rows:
        vec_status = "✅" if row["vectorized"] else "❌"
        chunks = row["vector_chunks"] or 0
        print(f"  [{row['book_id'][:8]}] 《{row['title']}》")
        print(f"      分类: {row['category']} | 类型: {row['file_type']} | 向量: {vec_status} ({chunks} 块)")
    print()


def show_stats():
    """显示统计信息"""
    db_path = "/root/library/klib.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # SQLite 统计
    cursor.execute("SELECT COUNT(*) FROM books")
    total_docs = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM books WHERE vectorized = 1")
    vectorized_docs = cursor.fetchone()[0]

    conn.close()

    print("📊 知识库统计")
    print(f"   文档数量: {total_docs}")
    print(f"   已向量化: {vectorized_docs}")

    # ChromaDB 统计
    try:
        import chromadb
        client = chromadb.PersistentClient(path=CHROMADB_DIR)
        collection = client.get_collection(CHROMADB_COLLECTION)
        print(f"   向量块数: {collection.count()}")
    except Exception:
        pass

    print()


def print_results(results, mode: str):
    """打印搜索结果"""
    if not results:
        print(f"🔍 {mode} 搜索: 未找到结果")
        return

    print(f"🔍 {mode} 搜索结果 ({len(results)} 条):\n")
    for i, r in enumerate(results):
        print(f"[{i+1}] 《{r['title']}》")
        if r.get("chapter"):
            print(f"    分类: {r['chapter']}")
        print(f"    得分: {r['score']}")
        text = r["text"]
        if len(text) > 300:
            text = text[:300] + "..."
        print(f"    内容: {text}\n")


def main():
    parser = argparse.ArgumentParser(description="知识库搜索")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # keyword 搜索
    kw_parser = subparsers.add_parser("keyword", help="FTS5 关键词搜索")
    kw_parser.add_argument("--query", "-q", required=True, help="搜索关键词")
    kw_parser.add_argument("--top_k", "-k", type=int, default=5, help="返回结果数")

    # vector 搜索
    vec_parser = subparsers.add_parser("vector", help="向量语义搜索")
    vec_parser.add_argument("--query", "-q", required=True, help="搜索语义")
    vec_parser.add_argument("--top_k", "-k", type=int, default=5, help="返回结果数")

    # list 命令
    subparsers.add_parser("list", help="列出所有文档")

    # stats 命令
    subparsers.add_parser("stats", help="显示统计信息")

    args = parser.parse_args()

    if args.command == "keyword":
        results = search_keyword(args.query, args.top_k)
        print_results(results, "关键词(FTS5)")

    elif args.command == "vector":
        results = search_vector(args.query, args.top_k)
        print_results(results, "向量(ChromaDB)")

    elif args.command == "list":
        list_docs()

    elif args.command == "stats":
        show_stats()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()