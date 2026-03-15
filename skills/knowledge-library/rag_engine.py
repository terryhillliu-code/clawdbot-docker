import os, time, requests, chromadb
from config import EMBEDDING_API_KEY, EMBEDDING_BASE_URL, EMBEDDING_MODEL, EMBEDDING_DIMENSION, CHROMADB_DIR, DEFAULT_COLLECTION

def get_embeddings(texts, batch_size=10):
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        resp = requests.post(f"{EMBEDDING_BASE_URL}/embeddings",
            headers={"Authorization": f"Bearer {EMBEDDING_API_KEY}", "Content-Type": "application/json"},
            json={"model": EMBEDDING_MODEL, "input": batch, "dimension": EMBEDDING_DIMENSION}, timeout=30)
        resp.raise_for_status()
        embeddings = [item["embedding"] for item in sorted(resp.json()["data"], key=lambda x: x["index"])]
        all_embeddings.extend(embeddings)
        if i + batch_size < len(texts):
            time.sleep(0.3)
    return all_embeddings

_client = None
def get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=CHROMADB_DIR)
    return _client

def get_collection(name=DEFAULT_COLLECTION):
    return get_client().get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})

def embed_document(doc_id, chunks, title="", category="", tags=None):
    if not chunks:
        return 0
    collection = get_collection()
    texts = [c["text"] for c in chunks]
    embeddings = get_embeddings(texts)
    # 使用序号作为唯一ID，避免重复
    ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = []
    for i, c in enumerate(chunks):
        metadatas.append({
            "doc_id": doc_id,
            "title": title,
            "category": category,
            "chapter": c.get("chapter", ""),
            "chunk_index": i,
            "char_count": c.get("char_count", len(c["text"])),
            "tags": ",".join(tags) if tags else "",
            "ingested_at": time.strftime("%Y-%m-%d %H:%M")
        })
    batch_size = 40
    for i in range(0, len(ids), batch_size):
        collection.upsert(
            ids=ids[i:i+batch_size],
            embeddings=embeddings[i:i+batch_size],
            documents=texts[i:i+batch_size],
            metadatas=metadatas[i:i+batch_size]
        )
    return len(ids)

def search(query, top_k=5, doc_id=None, category=None, tag=None):
    collection = get_collection()
    if collection.count() == 0:
        return []
    query_embedding = get_embeddings([query])[0]
    where_filter = None
    if doc_id:
        where_filter = {"doc_id": doc_id}
    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, collection.count()),
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )
    except:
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
                "text": doc_text,
                "doc_id": meta.get("doc_id", ""),
                "title": meta.get("title", ""),
                "chapter": meta.get("chapter", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "category": meta.get("category", ""),
                "score": round(1 - distance, 4)
            })
    return items

def delete_doc_chunks(doc_id):
    collection = get_collection()
    try:
        results = collection.get(where={"doc_id": doc_id}, include=[])
        if results and results["ids"]:
            collection.delete(ids=results["ids"])
            return len(results["ids"])
    except:
        pass
    return 0

def get_stats():
    collection = get_collection()
    count = collection.count()
    doc_ids = set()
    if count > 0:
        try:
            results = collection.get(include=["metadatas"], limit=min(count, 10000))
            for meta in results["metadatas"]:
                doc_ids.add(meta.get("doc_id", "unknown"))
        except:
            pass
    return {"total_chunks": count, "total_documents": len(doc_ids), "collection_name": DEFAULT_COLLECTION, "storage_path": CHROMADB_DIR}

def get_vectorized_chunks_by_category():
    """按分类统计已向量化的块数"""
    collection = get_collection()
    count = collection.count()
    category_counts = {}
    if count > 0:
        results = collection.get(include=["metadatas"], limit=min(count, 10000))
        for meta in results["metadatas"]:
            cat = meta.get("category", "未分类")
            category_counts[cat] = category_counts.get(cat, 0) + 1
    return category_counts
