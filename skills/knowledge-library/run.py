#!/usr/bin/env python3
"""知识库 Skill CLI"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import *

def main():
    if len(sys.argv) < 2:
        print("用法：run.py <命令> [参数...]")
        print("命令：ingest, list, info, search, ask, summarize, extract, crossref, note, tag, export, knowledge-map, delete, status, stats")
        return
    cmd = sys.argv[1]

    if cmd == "ingest":
        if len(sys.argv) < 3:
            print("用法：run.py ingest <file> [--title T] [--category C] [--tags t1,t2] [--author A]")
            return
        file_path = sys.argv[2]
        title = _get_arg("--title")
        category = _get_arg("--category", "未分类")
        tags_str = _get_arg("--tags", "")
        author = _get_arg("--author", "")
        tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else None
        import ingest
        result, error = ingest.ingest_file(file_path, title=title, category=category, tags=tags, author=author)
        if error:
            print(f"❌ {error}")
            return
        print(f"📄 解析完成：{result['title']}")
        print(f"   章节：{result['chapters']}, 分块：{result['chunks']}, 字符：{result['total_chars']:,}")
        print(f"   文档 ID: {result['doc_id']}")
        print("🔄 生成向量...")
        import rag_engine
        embedded = rag_engine.embed_document(doc_id=result['doc_id'], chunks=result['all_chunks'], title=result['title'], category=category, tags=tags)
        print(f"✅ 入库完成！{embedded} 个向量块")

    elif cmd == "list":
        import library_db
        docs = library_db.list_documents(category=_get_arg("--category"), tag=_get_arg("--tag"))
        if not docs:
            print("📚 知识库为空")
            return
        print(f"📚 文档列表 ({len(docs)} 个):\n")
        for d in docs:
            tags = f" 🏷️{d['tags']}" if d.get('tags') else ""
            print(f"  [{d['doc_id']}] 《{d['title']}》 {d['category']}{tags}")
            print(f"          {d.get('total_chunks',0)} 块 | {d.get('total_chars',0):,} 字")

    elif cmd == "info":
        if len(sys.argv) < 3:
            print("用法：run.py info <doc_id>")
            return
        import library_db
        doc = library_db.get_document(sys.argv[2])
        print(json.dumps(doc, ensure_ascii=False, indent=2, default=str) if doc else f"❌ 不存在：{sys.argv[2]}")

    elif cmd == "search":
        if len(sys.argv) < 3:
            print("用法：run.py search <query> [--top_k N]")
            return
        import rag_engine
        results = rag_engine.search(sys.argv[2], top_k=int(_get_arg("--top_k", "5")), doc_id=_get_arg("--doc_id"))
        if not results:
            print("🔍 未找到")
            return
        print(f"🔍 搜索结果 ({len(results)} 条):\n")
        for i, r in enumerate(results):
            print(f"[{i+1}] 相似度：{r['score']} | 《{r['title']}》 {r.get('chapter','')}")
            print(f"    {r['text'][:200]}...\n")

    elif cmd == "ask":
        if len(sys.argv) < 3:
            print("用法：run.py ask <question> [--doc_id ID]")
            return
        import reader
        print(reader.ask(sys.argv[2], doc_id=_get_arg("--doc_id")))

    elif cmd == "summarize":
        if len(sys.argv) < 3:
            print("用法：run.py summarize <doc_id> [--style brief|detailed|outline]")
            return
        import reader
        print(reader.summarize(sys.argv[2], style=_get_arg("--style", "detailed")))

    elif cmd == "extract":
        if len(sys.argv) < 3:
            print("用法：run.py extract <doc_id> [--focus TOPIC]")
            return
        import reader
        print(reader.extract_knowledge(sys.argv[2], focus=_get_arg("--focus")))

    elif cmd == "crossref":
        if len(sys.argv) < 3:
            print("用法：run.py crossref <question>")
            return
        import reader
        print(reader.cross_reference(sys.argv[2]))

    elif cmd == "note":
        if len(sys.argv) < 4:
            print("用法：run.py note <doc_id> <content>")
            return
        import library_db
        print(f"✅ 笔记已保存 (ID: {library_db.add_note(sys.argv[2], sys.argv[3])})")

    elif cmd == "tag":
        if len(sys.argv) < 4:
            print("用法：run.py tag <doc_id> <tag1,tag2>")
            return
        import library_db
        tags = [t.strip() for t in sys.argv[3].split(",")]
        library_db.add_tags(sys.argv[2], tags)
        print(f"✅ 标签已添加：{tags}")

    elif cmd == "export":
        if len(sys.argv) < 3:
            print("用法：run.py export <doc_id> [--format md|json]")
            return
        import exporter
        filepath, error = exporter.export_doc_notes(sys.argv[2], format=_get_arg("--format", "md"))
        print(f"❌ {error}" if error else f"✅ 导出成功：{filepath}")

    elif cmd == "knowledge-map":
        import exporter
        print(f"✅ 已导出：{exporter.export_knowledge_map(category=_get_arg('--category'))}")

    elif cmd == "delete":
        if len(sys.argv) < 3:
            print("用法：run.py delete <doc_id>")
            return
        import library_db, rag_engine
        doc = library_db.get_document(sys.argv[2])
        if not doc:
            print(f"❌ 不存在：{sys.argv[2]}")
            return
        deleted = rag_engine.delete_doc_chunks(sys.argv[2])
        library_db.delete_document(sys.argv[2])
        print(f"✅ 已删除《{doc['title']}》({deleted} 向量块)")

    elif cmd == "status":
        import library_db, rag_engine
        db_stats = library_db.get_vectorization_progress_by_category()
        vectorized = rag_engine.get_vectorized_chunks_by_category()
        print("📊 向量化进度\n")
        total_docs = total_chunks = total_vectorized = 0
        for cat in ["Core", "Important", "Reference"]:
            info = db_stats.get(cat, {"doc_count": 0, "total_chunks": 0})
            vec_count = vectorized.get(cat, 0)
            total = info["total_chunks"]
            total_docs += info["doc_count"]
            total_chunks += total
            total_vectorized += vec_count
            if total > 0:
                progress = (vec_count / total) * 100
                bar = "█" * int(progress/5) + "░" * (20 - int(progress/5))
                print(f"  {cat}: [{bar}] {progress:.1f}% ({vec_count}/{total} 块)")
            else:
                print(f"  {cat}: 暂无文档")
        print(f"\n  总计：{total_docs} 个文档 | {total_chunks} 个分块")
        pct = (total_vectorized/total_chunks*100) if total_chunks > 0 else 0
        print(f"  已向量化：{total_vectorized} 块 ({pct:.1f}%)")

    elif cmd == "stats":
        import library_db, rag_engine
        db = library_db.get_stats()
        rag = rag_engine.get_stats()
        print("📊 知识库统计")
        print(f"   文档数量：{db['total_docs']}")
        print(f"   总分块数：{db['total_chunks']}")
        print(f"   总字符数：{db['total_chars']:,}")
        print(f"   笔记数量：{db['total_notes']}")
        print(f"   知识条目：{db['total_knowledge']}")
        print(f"   分类：{', '.join(db['categories']) if db['categories'] else '无'}")
        print(f"   标签：{', '.join(db['all_tags']) if db['all_tags'] else '无'}")
        print(f"\n   向量库：{rag['total_chunks']} chunks")

    else:
        print(f"未知命令：{cmd}")

def _get_arg(name, default=None):
    try:
        return sys.argv[sys.argv.index(name) + 1]
    except:
        return default

if __name__ == "__main__":
    main()
