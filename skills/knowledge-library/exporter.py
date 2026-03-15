import os, time, json
from config import EXPORTS_DIR
import library_db

def export_doc_notes(doc_id, format="md"):
    doc = library_db.get_document(doc_id)
    if not doc:
        return None, "文档不存在"
    notes = library_db.get_notes(doc_id)
    knowledge = library_db.get_knowledge_items(doc_id)
    if format == "md":
        content = f"# 《{doc['title']}》阅读笔记\n\n- 作者: {doc.get('author', '未知')}\n- 分类: {doc.get('category', '未分类')}\n- 标签: {doc.get('tags', '')}\n\n"
        if notes:
            content += "## 📝 笔记\n\n"
            for n in notes:
                content += f"### [{n['note_type']}]\n{n['content']}\n\n---\n\n"
        if knowledge:
            content += "## 🧠 知识点\n\n"
            for k in knowledge:
                star = "⭐ " if k.get('importance') == 'high' else ""
                content += f"- {star}**{k['concept']}**: {k['explanation']}\n"
    else:
        content = json.dumps({"document": dict(doc), "notes": notes, "knowledge": knowledge}, ensure_ascii=False, indent=2, default=str)
    ext = "md" if format == "md" else "json"
    filename = f"{doc_id}_{doc['title'][:20]}.{ext}"
    filepath = os.path.join(EXPORTS_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    return filepath, None

def export_knowledge_map(category=None):
    knowledge = library_db.get_knowledge_items()
    docs = library_db.list_documents(category=category)
    content = f"# 📚 知识图谱\n\n生成时间: {time.strftime('%Y-%m-%d %H:%M')}\n文档总数: {len(docs)}\n知识点总数: {len(knowledge)}\n\n"
    by_doc = {}
    for k in knowledge:
        did = k.get('doc_id', 'unknown')
        if did not in by_doc:
            doc = library_db.get_document(did)
            by_doc[did] = {"title": doc['title'] if doc else did, "items": []}
        by_doc[did]["items"].append(k)
    for did, info in by_doc.items():
        content += f"\n## 《{info['title']}》\n\n"
        for item in info["items"]:
            star = "⭐ " if item.get('importance') == 'high' else ""
            content += f"- {star}**{item['concept']}**: {item['explanation']}\n"
    filepath = os.path.join(EXPORTS_DIR, f"knowledge_map_{time.strftime('%Y%m%d')}.md")
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    return filepath
