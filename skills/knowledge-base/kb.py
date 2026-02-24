#!/usr/bin/env python3
"""个人知识库 - 基于关键词和TF-IDF的轻量检索"""

import json
import argparse
import math
import re
import os
from datetime import datetime
from pathlib import Path
from collections import Counter

KB_DIR = Path("/root/downloads/knowledge-base")
DOCS_DIR = KB_DIR / "documents"
INDEX_FILE = KB_DIR / "index.json"
CHUNKS_DIR = KB_DIR / "chunks"

CHUNK_SIZE = 500  # 每个文本块的字符数
CHUNK_OVERLAP = 100  # 块之间重叠的字符数


def init_kb():
    """初始化知识库目录"""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    if not INDEX_FILE.exists():
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump({"documents": [], "total_chunks": 0}, f, ensure_ascii=False, indent=2)


def load_index():
    """加载索引"""
    init_kb()
    with open(INDEX_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_index(index):
    """保存索引"""
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def read_file(filepath):
    """读取文件内容"""
    filepath = Path(filepath)
    suffix = filepath.suffix.lower()

    if suffix in (".txt", ".md", ".markdown", ".rst", ".csv", ".log", ".json", ".yaml", ".yml"):
        return filepath.read_text(encoding="utf-8", errors="ignore")
    elif suffix == ".pdf":
        # 简单的PDF文本提取
        try:
            import subprocess
            result = subprocess.run(
                ["python3", "-c", f"""
import sys
try:
    # 尝试用 pdfminer
    from pdfminer.high_level import extract_text
    print(extract_text('{filepath}'))
except ImportError:
    # 回退到简单方式
    with open('{filepath}', 'rb') as f:
        data = f.read()
    # 提取可见文本
    text = data.decode('utf-8', errors='ignore')
    import re
    texts = re.findall(r'[\u4e00-\u9fff\w\s.,;:!?]+', text)
    print(' '.join(texts))
"""],
                capture_output=True, text=True, timeout=30
            )
            return result.stdout
        except:
            return filepath.read_text(encoding="utf-8", errors="ignore")
    else:
        return filepath.read_text(encoding="utf-8", errors="ignore")


def split_chunks(text, source_name):
    """将文本分块"""
    chunks = []
    text = text.strip()
    if not text:
        return chunks

    # 先按段落分
    paragraphs = re.split(r'\n\s*\n', text)

    current_chunk = ""
    chunk_idx = 0

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current_chunk) + len(para) < CHUNK_SIZE:
            current_chunk += "\n\n" + para if current_chunk else para
        else:
            if current_chunk:
                chunks.append({
                    "id": f"{source_name}_{chunk_idx}",
                    "source": source_name,
                    "index": chunk_idx,
                    "text": current_chunk.strip(),
                })
                chunk_idx += 1

            # 如果单段超长，再切分
            if len(para) > CHUNK_SIZE:
                for i in range(0, len(para), CHUNK_SIZE - CHUNK_OVERLAP):
                    sub = para[i:i + CHUNK_SIZE]
                    if sub.strip():
                        chunks.append({
                            "id": f"{source_name}_{chunk_idx}",
                            "source": source_name,
                            "index": chunk_idx,
                            "text": sub.strip(),
                        })
                        chunk_idx += 1
                current_chunk = ""
            else:
                current_chunk = para

    if current_chunk.strip():
        chunks.append({
            "id": f"{source_name}_{chunk_idx}",
            "source": source_name,
            "index": chunk_idx,
            "text": current_chunk.strip(),
        })

    return chunks


def tokenize(text):
    """简单分词（中英文混合）"""
    # 英文按空格和标点分词，中文按字分
    words = []
    # 英文单词
    words.extend(re.findall(r'[a-zA-Z]+', text.lower()))
    # 中文（按2-4字切分）
    chinese = re.findall(r'[\u4e00-\u9fff]+', text)
    for seg in chinese:
        for i in range(len(seg)):
            for n in [2, 3, 4]:
                if i + n <= len(seg):
                    words.append(seg[i:i+n])
            words.append(seg[i])
    return words


def compute_score(query_tokens, chunk_text):
    """计算查询与文本块的匹配分数"""
    chunk_lower = chunk_text.lower()
    chunk_tokens = tokenize(chunk_text)
    chunk_counter = Counter(chunk_tokens)
    total_tokens = len(chunk_tokens) if chunk_tokens else 1

    score = 0.0

    for qt in query_tokens:
        # 精确包含加分
        if qt in chunk_lower:
            score += 3.0

        # 词频加分
        tf = chunk_counter.get(qt, 0) / total_tokens
        score += tf * 2.0

    # 长查询匹配加分（连续匹配）
    query_str = " ".join(query_tokens)
    if query_str in chunk_lower:
        score += 5.0

    return score


def import_file(filepath):
    """导入单个文件"""
    filepath = Path(filepath)
    if not filepath.exists():
        print(f"❌ 文件不存在: {filepath}")
        return

    init_kb()
    index = load_index()

    # 检查是否已导入
    source_name = filepath.name
    if any(d["name"] == source_name for d in index["documents"]):
        print(f"⚠️ 「{source_name}」已在知识库中，跳过")
        return

    # 读取和分块
    text = read_file(filepath)
    if not text.strip():
        print(f"⚠️ 文件内容为空: {filepath}")
        return

    chunks = split_chunks(text, source_name)

    # 保存块
    chunk_file = CHUNKS_DIR / f"{source_name}.json"
    with open(chunk_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    # 更新索引
    index["documents"].append({
        "name": source_name,
        "path": str(filepath),
        "chunks": len(chunks),
        "size": filepath.stat().st_size,
        "imported": datetime.now().isoformat(),
    })
    index["total_chunks"] = sum(d["chunks"] for d in index["documents"])
    save_index(index)

    print(f"✅ 已导入「{source_name}」")
    print(f"   分块数: {len(chunks)}")
    print(f"   文件大小: {filepath.stat().st_size / 1024:.1f} KB")


def import_dir(dirpath):
    """导入目录下所有文件"""
    dirpath = Path(dirpath)
    if not dirpath.exists():
        print(f"❌ 目录不存在: {dirpath}")
        return

    supported = {".txt", ".md", ".markdown", ".rst", ".csv", ".log", ".json", ".yaml", ".yml", ".pdf"}
    files = [f for f in dirpath.rglob("*") if f.is_file() and f.suffix.lower() in supported]

    if not files:
        print(f"📭 目录中没有可导入的文件")
        return

    print(f"📁 找到 {len(files)} 个文件\n")
    for f in files:
        import_file(f)


def search(query, top=5):
    """搜索知识库"""
    init_kb()
    index = load_index()

    if not index["documents"]:
        print("📭 知识库为空，请先导入文档")
        return

    query_tokens = tokenize(query)

    # 加载所有块并评分
    scored = []
    for doc in index["documents"]:
        chunk_file = CHUNKS_DIR / f"{doc['name']}.json"
        if not chunk_file.exists():
            continue
        with open(chunk_file, encoding="utf-8") as f:
            chunks = json.load(f)
        for chunk in chunks:
            score = compute_score(query_tokens, chunk["text"])
            if score > 0:
                scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = scored[:top]

    if not results:
        print(f"🔍 未找到与「{query}」相关的内容")
        return

    print(f"🔍 搜索「{query}」找到 {len(scored)} 条结果，显示前 {len(results)} 条：\n")
    for i, (score, chunk) in enumerate(results, 1):
        text_preview = chunk["text"][:200].replace("\n", " ")
        if len(chunk["text"]) > 200:
            text_preview += "..."
        print(f"  [{i}] 相关度: {score:.1f}  来源: {chunk['source']}")
        print(f"      {text_preview}")
        print()


def list_docs():
    """列出知识库中的文档"""
    init_kb()
    index = load_index()

    if not index["documents"]:
        print("📭 知识库为空")
        return

    print(f"🧠 知识库共 {len(index['documents'])} 个文档，{index['total_chunks']} 个文本块：\n")
    for i, doc in enumerate(index["documents"], 1):
        size_kb = doc.get("size", 0) / 1024
        print(f"  {i}. {doc['name']}")
        print(f"     分块: {doc['chunks']}  大小: {size_kb:.1f}KB  导入: {doc['imported'][:10]}")
        print()


def remove_doc(name):
    """删除文档"""
    init_kb()
    index = load_index()

    found = None
    for doc in index["documents"]:
        if name.lower() in doc["name"].lower():
            found = doc
            break

    if not found:
        print(f"❌ 未找到文档「{name}」")
        return

    # 删除块文件
    chunk_file = CHUNKS_DIR / f"{found['name']}.json"
    if chunk_file.exists():
        chunk_file.unlink()

    # 更新索引
    index["documents"] = [d for d in index["documents"] if d["name"] != found["name"]]
    index["total_chunks"] = sum(d["chunks"] for d in index["documents"])
    save_index(index)

    print(f"✅ 已从知识库删除「{found['name']}」")


def stats():
    """知识库统计"""
    init_kb()
    index = load_index()

    doc_count = len(index["documents"])
    chunk_count = index.get("total_chunks", 0)
    total_size = sum(d.get("size", 0) for d in index["documents"])

    print(f"🧠 知识库统计")
    print(f"   文档数: {doc_count}")
    print(f"   文本块: {chunk_count}")
    print(f"   总大小: {total_size / 1024:.1f} KB")

    if index["documents"]:
        latest = max(index["documents"], key=lambda d: d.get("imported", ""))
        print(f"   最近导入: {latest['name']} ({latest['imported'][:10]})")


def main():
    parser = argparse.ArgumentParser(description="个人知识库")
    sub = parser.add_subparsers(dest="command")

    p_imp = sub.add_parser("import", help="导入文件")
    p_imp.add_argument("--file", required=True, help="文件路径")

    p_dir = sub.add_parser("import-dir", help="导入目录")
    p_dir.add_argument("--dir", required=True, help="目录路径")

    p_search = sub.add_parser("search", help="搜索")
    p_search.add_argument("--query", required=True, help="查询内容")
    p_search.add_argument("--top", type=int, default=5, help="返回条数")

    sub.add_parser("list", help="文档列表")

    p_rm = sub.add_parser("remove", help="删除文档")
    p_rm.add_argument("--name", required=True, help="文档名")

    sub.add_parser("stats", help="统计信息")

    args = parser.parse_args()

    if args.command == "import":
        import_file(args.file)
    elif args.command == "import-dir":
        import_dir(args.dir)
    elif args.command == "search":
        search(args.query, args.top)
    elif args.command == "list":
        list_docs()
    elif args.command == "remove":
        remove_doc(args.name)
    elif args.command == "stats":
        stats()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
