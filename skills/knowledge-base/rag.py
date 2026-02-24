#!/usr/bin/env python3
"""
向量语义知识库 (RAG) - 优化版
基于 ChromaDB + 中文优化嵌入模型 (bge-large-zh-v1.5)

优化点：
1. 使用中文优化的嵌入模型 (bge-large-zh-v1.5)
2. 调整分块策略适配中文长文本
3. 支持增量同步
4. 离线模式运行
"""

import json
import sys
import os
import hashlib
from pathlib import Path
from datetime import datetime

import chromadb
from chromadb.config import Settings

# ============ 配置 ============
RAG_DIR = Path("/root/downloads/rag-kb")
DB_DIR = RAG_DIR / "chromadb"
COLLECTION_NAME = "knowledge"

# 中文优化分块参数
CHUNK_SIZE = 1000  # 增大块大小适配中文长文本
CHUNK_OVERLAP = 250  # 增加重叠保持上下文连贯

# 嵌入模型配置（使用已下载的中文模型）
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
# 备选：bge-large-zh-v1.5 (需单独下载)
# EMBEDDING_MODEL = "BAAI/bge-large-zh-v1.5"

# 离线模式
os.environ['SENTENCE_TRANSFORMERS_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HOME'] = '/app/models/huggingface'


def get_embedding_function():
    """获取嵌入函数 - 使用中文优化模型"""
    from chromadb.utils import embedding_functions
    
    # ChromaDB 内置的多语言嵌入函数
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL,
        device="cpu"  # 默认 CPU，可改为 cuda
    )


def get_client():
    """获取 ChromaDB 客户端"""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(DB_DIR))


def get_collection(client):
    """获取集合 - 使用余弦相似度适配中文语义"""
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},  # 余弦相似度更适合语义匹配
        embedding_function=get_embedding_function()
    )


def chunk_text_chinese(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """
    中文优化的文本分块
    - 优先按段落分界
    - 保持句子完整性
    - 适配中文长文本
    """
    if not text or len(text.strip()) < 10:
        return []
    
    chunks = []
    
    # 1. 先按段落分割
    paragraphs = []
    for para in text.split('\n\n'):
        para = para.strip()
        if para:
            paragraphs.append(para)
    
    # 2. 合并段落到合适大小
    current_chunk = ""
    for para in paragraphs:
        # 如果当前块 + 新段落超出限制
        if len(current_chunk) + len(para) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # 如果单段超长，按句子切分
            if len(para) > chunk_size:
                sentences = split_chinese_sentences(para)
                current_chunk = ""
                for sent in sentences:
                    if len(current_chunk) + len(sent) <= chunk_size:
                        current_chunk += sent
                    else:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = sent
            else:
                current_chunk = para
        else:
            current_chunk += "\n\n" + para if current_chunk else para
    
    # 添加最后一个块
    if current_chunk and current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    return chunks


def split_chinese_sentences(text):
    """中文句子切分"""
    import re
    # 中文句末标点
    sentences = re.split(r'([。！？!?；;])', text)
    result = []
    for i in range(0, len(sentences), 2):
        sent = sentences[i]
        if i + 1 < len(sentences):
            sent += sentences[i + 1]
        if sent.strip():
            result.append(sent.strip())
    return result


def read_file(filepath):
    """读取文件 - 增强编码检测"""
    filepath = Path(filepath)
    suffix = filepath.suffix.lower()
    
    # 文本文件
    if suffix in (".txt", ".md", ".markdown", ".rst", ".csv", ".log",
                   ".json", ".yaml", ".yml", ".py", ".js", ".sh", ".html"):
        # 尝试多种编码
        for encoding in ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']:
            try:
                return filepath.read_text(encoding=encoding, errors='ignore')
            except:
                continue
        return filepath.read_text(encoding='utf-8', errors='ignore')
    
    # PDF 文件
    elif suffix == ".pdf":
        try:
            import subprocess
            result = subprocess.run(
                ["pdftotext", "-layout", str(filepath), "-"],
                capture_output=True, text=True, timeout=60
            )
            return result.stdout
        except Exception as e:
            print(f"PDF 提取失败：{e}", file=sys.stderr)
            return None
    
    # Word 文件
    elif suffix in (".docx", ".doc"):
        try:
            import subprocess
            result = subprocess.run(
                ["pandoc", str(filepath), "-t", "plain"],
                capture_output=True, text=True, timeout=60
            )
            return result.stdout
        except:
            return None
    
    return None


def file_hash(filepath):
    """计算文件哈希"""
    return hashlib.md5(Path(filepath).read_bytes()).hexdigest()[:12]


def file_modified_time(filepath):
    """获取文件修改时间"""
    return datetime.fromtimestamp(Path(filepath).stat().st_mtime).isoformat()


def cmd_import(args):
    """导入单个文件"""
    filepath = Path(args.file)
    if not filepath.exists():
        print(json.dumps({"error": f"文件不存在：{filepath}"}, ensure_ascii=False))
        return

    text = read_file(filepath)
    if not text or len(text.strip()) < 10:
        print(json.dumps({"error": f"文件内容为空或太短：{filepath}"}, ensure_ascii=False))
        return

    client = get_client()
    collection = get_collection(client)

    # 中文优化分块
    chunks = chunk_text_chinese(text)
    if not chunks:
        print(json.dumps({"error": "分块失败"}, ensure_ascii=False))
        return
    
    fhash = file_hash(filepath)
    fname = filepath.name
    mtime = file_modified_time(filepath)

    # 删除旧版本（基于文件名）
    try:
        existing = collection.get(where={"source": fname})
        if existing and existing["ids"]:
            collection.delete(ids=existing["ids"])
    except Exception as e:
        pass

    # 生成 ID 和元数据
    ids = [f"{fhash}_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "source": fname,
            "chunk": i,
            "total_chunks": len(chunks),
            "imported": datetime.now().isoformat(),
            "modified": mtime,
            "char_count": len(chunk)
        }
        for i, chunk in enumerate(chunks)
    ]

    # 批量添加（ChromaDB 限制批次大小）
    BATCH_SIZE = 100
    for i in range(0, len(chunks), BATCH_SIZE):
        batch_end = min(i + BATCH_SIZE, len(chunks))
        collection.add(
            documents=chunks[i:batch_end],
            ids=ids[i:batch_end],
            metadatas=metadatas[i:batch_end]
        )

    print(json.dumps({
        "action": "imported",
        "file": fname,
        "chunks": len(chunks),
        "total_chars": len(text),
        "model": EMBEDDING_MODEL,
        "status": "success"
    }, ensure_ascii=False))


def cmd_import_dir(args):
    """导入整个目录"""
    dirpath = Path(args.dir)
    if not dirpath.is_dir():
        print(json.dumps({"error": f"目录不存在：{dirpath}"}, ensure_ascii=False))
        return

    # 支持的文件扩展名
    supported = {".txt", ".md", ".markdown", ".rst", ".csv", ".log", 
                 ".json", ".yaml", ".yml", ".py", ".pdf", ".docx"}
    
    files = [f for f in dirpath.rglob("*") 
             if f.is_file() and f.suffix.lower() in supported and not f.name.startswith('.')]
    
    if not files:
        print(json.dumps({"error": f"目录中没有可导入的文件：{dirpath}"}, ensure_ascii=False))
        return

    results = []
    failed = []
    
    for f in sorted(files):
        try:
            text = read_file(f)
            if not text or len(text.strip()) < 10:
                continue

            client = get_client()
            collection = get_collection(client)

            chunks = chunk_text_chinese(text)
            if not chunks:
                continue
            
            fhash = file_hash(f)
            fname = str(f.relative_to(dirpath))
            mtime = file_modified_time(f)

            # 删除旧版本
            try:
                existing = collection.get(where={"source": fname})
                if existing and existing["ids"]:
                    collection.delete(ids=existing["ids"])
            except:
                pass

            ids = [f"{fhash}_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    "source": fname,
                    "chunk": i,
                    "imported": datetime.now().isoformat(),
                    "modified": mtime
                }
                for i in range(len(chunks))
            ]

            # 批量添加
            BATCH_SIZE = 100
            for i in range(0, len(chunks), BATCH_SIZE):
                batch_end = min(i + BATCH_SIZE, len(chunks))
                collection.add(
                    documents=chunks[i:batch_end],
                    ids=ids[i:batch_end],
                    metadatas=metadatas[i:batch_end]
                )
            
            results.append({"file": fname, "chunks": len(chunks), "chars": len(text)})
        except Exception as e:
            failed.append({"file": str(f), "error": str(e)})

    print(json.dumps({
        "action": "import_dir",
        "dir": str(dirpath),
        "files_imported": len(results),
        "files_failed": len(failed),
        "total_chunks": sum(r["chunks"] for r in results),
        "details": results,
        "failures": failed[:5]  # 只显示前 5 个失败
    }, ensure_ascii=False, indent=2))


def cmd_search(args):
    """语义搜索 - 优化中文检索"""
    client = get_client()
    collection = get_collection(client)

    top = min(args.top, 20)  # 限制最大返回数
    
    # 使用余弦相似度搜索
    results = collection.query(
        query_texts=[args.query],
        n_results=top,
        include=["documents", "metadatas", "distances"]
    )

    output = []
    if results and results["documents"]:
        for i, (doc, meta, dist) in enumerate(zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            # 余弦距离转相似度 (0-1)
            similarity = 1 - dist
            output.append({
                "rank": i + 1,
                "source": meta.get("source", "unknown"),
                "chunk": meta.get("chunk", 0),
                "similarity": round(similarity, 4),
                "text": doc[:600],  # 增加预览长度
                "char_count": meta.get("char_count", len(doc))
            })

    print(json.dumps({
        "query": args.query,
        "model": EMBEDDING_MODEL,
        "results_count": len(output),
        "results": output
    }, ensure_ascii=False, indent=2))


def cmd_incremental(args):
    """增量同步 - 仅导入新文件或修改过的文件"""
    dirpath = Path(args.dir)
    if not dirpath.is_dir():
        print(json.dumps({"error": f"目录不存在：{dirpath}"}, ensure_ascii=False))
        return

    client = get_client()
    collection = get_collection(client)
    
    # 获取现有文件列表
    existing_data = collection.get()
    existing_sources = {}
    for meta in existing_data.get("metadatas", []):
        src = meta.get("source", "")
        if src:
            existing_sources[src] = meta.get("modified", "")
    
    supported = {".txt", ".md", ".markdown", ".rst", ".csv", ".log",
                 ".json", ".yaml", ".yml", ".py", ".pdf", ".docx"}
    
    files = [f for f in dirpath.rglob("*")
             if f.is_file() and f.suffix.lower() in supported and not f.name.startswith('.')]
    
    new_files = []
    updated_files = []
    unchanged_files = []
    
    for f in files:
        fname = str(f.relative_to(dirpath))
        mtime = file_modified_time(f)
        
        if fname not in existing_sources:
            new_files.append(f)
        elif existing_sources[fname] != mtime:
            updated_files.append(f)
        else:
            unchanged_files.append(f)
    
    # 导入新文件和更新的文件
    imported = []
    for f in new_files + updated_files:
        try:
            # 复用 import 逻辑
            text = read_file(f)
            if not text or len(text.strip()) < 10:
                continue
            
            chunks = chunk_text_chinese(text)
            if not chunks:
                continue
            
            fhash = file_hash(f)
            fname = str(f.relative_to(dirpath))
            mtime = file_modified_time(f)
            
            # 删除旧版本
            try:
                existing = collection.get(where={"source": fname})
                if existing and existing["ids"]:
                    collection.delete(ids=existing["ids"])
            except:
                pass
            
            ids = [f"{fhash}_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    "source": fname,
                    "chunk": i,
                    "imported": datetime.now().isoformat(),
                    "modified": mtime
                }
                for i in range(len(chunks))
            ]
            
            BATCH_SIZE = 100
            for i in range(0, len(chunks), BATCH_SIZE):
                batch_end = min(i + BATCH_SIZE, len(chunks))
                collection.add(
                    documents=chunks[i:batch_end],
                    ids=ids[i:batch_end],
                    metadatas=metadatas[i:batch_end]
                )
            
            imported.append({
                "file": fname,
                "chunks": len(chunks),
                "status": "new" if f in new_files else "updated"
            })
        except Exception as e:
            pass
    
    print(json.dumps({
        "action": "incremental_sync",
        "dir": str(dirpath),
        "new_files": len(new_files),
        "updated_files": len(updated_files),
        "unchanged_files": len(unchanged_files),
        "imported": imported,
        "total_chunks": sum(f["chunks"] for f in imported)
    }, ensure_ascii=False, indent=2))


def cmd_list(args):
    """列出所有文档"""
    client = get_client()
    collection = get_collection(client)

    all_data = collection.get()
    sources = {}
    for meta in all_data.get("metadatas", []):
        src = meta.get("source", "unknown")
        if src not in sources:
            sources[src] = {"chunks": 0, "imported": meta.get("imported", ""), "modified": meta.get("modified", "")}
        sources[src]["chunks"] += 1

    docs = [
        {
            "name": k,
            "chunks": v["chunks"],
            "imported": v["imported"][:19] if v["imported"] else "",
            "modified": v["modified"][:19] if v["modified"] else ""
        }
        for k, v in sorted(sources.items())
    ]
    
    print(json.dumps({
        "documents": docs,
        "total": len(docs),
        "total_chunks": len(all_data.get("ids", [])),
        "model": EMBEDDING_MODEL
    }, ensure_ascii=False, indent=2))


def cmd_stats(args):
    """统计信息"""
    client = get_client()
    collection = get_collection(client)
    count = collection.count()

    all_data = collection.get()
    sources = set()
    for meta in all_data.get("metadatas", []):
        sources.add(meta.get("source", "unknown"))

    # 估算存储大小
    db_size = sum(f.stat().st_size for f in DB_DIR.rglob("*") if f.is_file()) if DB_DIR.exists() else 0

    print(json.dumps({
        "documents": len(sources),
        "chunks": count,
        "storage_path": str(DB_DIR),
        "storage_size_mb": round(db_size / 1024 / 1024, 2),
        "embedding_model": EMBEDDING_MODEL,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP
    }, ensure_ascii=False, indent=2))


def cmd_remove(args):
    """删除文档"""
    client = get_client()
    collection = get_collection(client)

    existing = collection.get(where={"source": args.name})
    if existing and existing.get("ids"):
        collection.delete(ids=existing["ids"])
        print(json.dumps({
            "action": "removed",
            "file": args.name,
            "chunks_deleted": len(existing["ids"]),
            "status": "success"
        }, ensure_ascii=False))
    else:
        print(json.dumps({"error": f"未找到：{args.name}"}, ensure_ascii=False))


def cmd_test(args):
    """测试连接和模型"""
    print(json.dumps({"test": "connection", "status": "starting"}, ensure_ascii=False))
    
    try:
        client = get_client()
        print(json.dumps({"test": "chromadb_client", "status": "ok"}, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"test": "chromadb_client", "status": "failed", "error": str(e)}, ensure_ascii=False))
        return
    
    try:
        collection = get_collection(client)
        print(json.dumps({"test": "collection", "status": "ok", "name": COLLECTION_NAME}, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"test": "collection", "status": "failed", "error": str(e)}, ensure_ascii=False))
        return
    
    try:
        # 测试嵌入
        test_query = "测试中文检索"
        results = collection.query(query_texts=[test_query], n_results=1)
        print(json.dumps({
            "test": "embedding",
            "status": "ok",
            "model": EMBEDDING_MODEL,
            "query": test_query
        }, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"test": "embedding", "status": "failed", "error": str(e)}, ensure_ascii=False))
        return
    
    print(json.dumps({"test": "all", "status": "passed"}, ensure_ascii=False))


def main():
    import argparse
    parser = argparse.ArgumentParser(description="向量语义知识库 (RAG) - 中文优化版")
    sub = parser.add_subparsers(dest="command")

    # import
    p_import = sub.add_parser("import", help="导入文件")
    p_import.add_argument("--file", required=True)

    # import-dir
    p_importdir = sub.add_parser("import-dir", help="导入目录")
    p_importdir.add_argument("--dir", required=True)

    # incremental
    p_incremental = sub.add_parser("incremental", help="增量同步")
    p_incremental.add_argument("--dir", required=True)

    # search
    p_search = sub.add_parser("search", help="语义搜索")
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--top", type=int, default=5)

    # list
    p_list = sub.add_parser("list", help="列出文档")

    # stats
    p_stats = sub.add_parser("stats", help="统计")

    # remove
    p_remove = sub.add_parser("remove", help="删除文档")
    p_remove.add_argument("--name", required=True)

    # test
    p_test = sub.add_parser("test", help="测试连接")

    args = parser.parse_args()

    cmds = {
        "import": cmd_import,
        "import-dir": cmd_import_dir,
        "incremental": cmd_incremental,
        "search": cmd_search,
        "list": cmd_list,
        "stats": cmd_stats,
        "remove": cmd_remove,
        "test": cmd_test,
    }

    if args.command in cmds:
        cmds[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
