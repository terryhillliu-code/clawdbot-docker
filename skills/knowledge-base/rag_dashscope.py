#!/usr/bin/env python3
"""RAG 知识库 - DashScope Embedding 版本"""
import json
import sys
import os
import hashlib
import requests
from pathlib import Path
import chromadb

RAG_DIR = Path("/root/downloads/rag-kb")
DB_DIR = RAG_DIR / "chromadb_dashscope"
COLLECTION_NAME = "knowledge_v2"
CHUNK_SIZE = 1000

DASHSCOPE_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "sk-70d377bd717b4f8abe405bff72427147")
EMBEDDING_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
EMBEDDING_MODEL = "text-embedding-v3"


class DashScopeEmbedding(chromadb.EmbeddingFunction):
    def __init__(self):
        pass
    """DashScope Embedding - 兼容 ChromaDB 接口"""
    
    def name(self) -> str:
        return "dashscope_embedding"
    
    def __call__(self, input):
        if isinstance(input, str):
            input = [input]
        
        headers = {
            "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {"model": EMBEDDING_MODEL, "input": input, "encoding_format": "float"}
        
        response = requests.post(EMBEDDING_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return [item["embedding"] for item in result["data"]]


def get_client():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(DB_DIR))


def get_collection(client):
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
        embedding_function=DashScopeEmbedding()
    )


def chunk_text(text, chunk_size=CHUNK_SIZE):
    if not text or len(text.strip()) < 10:
        return []
    chunks = []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    current = ""
    for para in paragraphs:
        if len(current) + len(para) > chunk_size:
            if current:
                chunks.append(current.strip())
            current = para[:chunk_size] if len(para) > chunk_size else para
        else:
            current = f"{current}\n\n{para}" if current else para
    if current:
        chunks.append(current.strip())
    return chunks


def cmd_search(query, top_k=5):
    collection = get_collection(get_client())
    results = collection.query(query_texts=[query], n_results=top_k)
    
    output = []
    if results["documents"] and results["documents"][0]:
        for i, (doc, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            output.append({
                "rank": i + 1,
                "score": round(1 - dist, 3),
                "source": meta.get("source", "unknown"),
                "text": doc[:500] + "..." if len(doc) > 500 else doc
            })
    return output


def cmd_stats():
    collection = get_collection(get_client())
    return {"total_chunks": collection.count(), "db_path": str(DB_DIR)}


def cmd_add(text, source="manual"):
    collection = get_collection(get_client())
    chunks = chunk_text(text)
    if not chunks:
        return {"added": 0}
    
    ids = [hashlib.md5(f"{source}:{c}".encode()).hexdigest()[:16] for c in chunks]
    metadatas = [{"source": source} for _ in chunks]
    collection.add(documents=chunks, ids=ids, metadatas=metadatas)
    return {"added": len(chunks), "source": source}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: rag_dashscope.py <search|stats|add> [参数]")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "search":
        query = sys.argv[2] if len(sys.argv) > 2 else "测试"
        top_k = int(sys.argv[3]) if len(sys.argv) > 3 else 5
        print(json.dumps(cmd_search(query, top_k), ensure_ascii=False, indent=2))
    elif cmd == "stats":
        print(json.dumps(cmd_stats(), ensure_ascii=False, indent=2))
    elif cmd == "add":
        text = sys.argv[2] if len(sys.argv) > 2 else "测试文档"
        source = sys.argv[3] if len(sys.argv) > 3 else "manual"
        print(json.dumps(cmd_add(text, source), ensure_ascii=False, indent=2))
    else:
        print(f"未知命令: {cmd}")
