import os, json, requests
from config import EMBEDDING_API_KEY, TEXTS_DIR
import rag_engine, library_db

LLM_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "sk-70d377bd717b4f8abe405bff72427147")
LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
LLM_MODEL = "qwen-plus"

def call_llm(messages, temperature=0.7, max_tokens=4096):
    resp = requests.post(f"{LLM_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
        json={"model": LLM_MODEL, "messages": messages, "temperature": temperature, "max_tokens": max_tokens},
        timeout=120)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

def ask(question, doc_id=None, top_k=6):
    results = rag_engine.search(question, top_k=top_k, doc_id=doc_id)
    if not results:
        return "知识库中没有找到相关内容。请先导入文档。"
    context_parts = []
    sources = set()
    for r in results:
        source_info = f"[{r['title']}]"
        if r['chapter']:
            source_info += f" {r['chapter']}"
        context_parts.append(f"{source_info}\n{r['text']}")
        sources.add(r['title'])
    context = "\n\n---\n\n".join(context_parts)
    messages = [
        {"role": "system", "content": "你是知识库阅读助手。根据提供的文档内容回答用户问题。\n规则：\n1. 只基于提供的内容回答，不要编造\n2. 如果内容不足以回答，明确说明\n3. 引用来源文档名称\n4. 回答要结构化、清晰"},
        {"role": "user", "content": f"参考内容：\n{context}\n\n问题：{question}"}
    ]
    answer = call_llm(messages)
    for r in results:
        if r.get('doc_id'):
            library_db.log_reading(r['doc_id'], "ask", question[:100])
    return f"{answer}\n\n📚 参考来源: {', '.join(sources)}"

def summarize(doc_id, style="detailed"):
    doc = library_db.get_document(doc_id)
    if not doc:
        return f"文档不存在: {doc_id}"
    text_path = os.path.join(TEXTS_DIR, f"{doc_id}.txt")
    if not os.path.exists(text_path):
        return "文档文本文件不存在"
    with open(text_path, 'r', encoding='utf-8') as f:
        text = f.read()[:20000]
    chapters_info = ""
    chapters_path = os.path.join(TEXTS_DIR, f"{doc_id}_chapters.json")
    if os.path.exists(chapters_path):
        with open(chapters_path, 'r', encoding='utf-8') as f:
            chapters = json.load(f)
        chapters_info = "\n章节列表:\n" + "\n".join([f"- {c['title']}" for c in chapters[:30]])
    style_prompts = {"brief": "生成200字以内的简要摘要。", "detailed": "生成详细摘要，包括主要观点、关键论据和结论，800-1500字。", "outline": "生成结构化大纲，列出各章节的核心内容。"}
    messages = [
        {"role": "system", "content": "你是专业的阅读分析师。"},
        {"role": "user", "content": f"请为以下文档生成摘要。\n\n文档标题: {doc['title']}\n作者: {doc.get('author', '未知')}\n{chapters_info}\n\n文档内容（部分）:\n{text}\n\n要求: {style_prompts.get(style, style_prompts['detailed'])}"}
    ]
    summary = call_llm(messages, max_tokens=2000)
    library_db.add_note(doc_id, summary, note_type=f"summary_{style}")
    library_db.log_reading(doc_id, "summarize", style)
    return summary

def extract_knowledge(doc_id, focus=None):
    doc = library_db.get_document(doc_id)
    if not doc:
        return f"文档不存在: {doc_id}"
    text_path = os.path.join(TEXTS_DIR, f"{doc_id}.txt")
    with open(text_path, 'r', encoding='utf-8') as f:
        text = f.read()[:15000]
    focus_hint = f"\n请特别关注与「{focus}」相关的知识点。" if focus else ""
    messages = [
        {"role": "system", "content": "你是知识提取专家。从文档中提取结构化的知识条目。"},
        {"role": "user", "content": f"从以下文档中提取关键知识点。\n\n文档: {doc['title']}\n{focus_hint}\n\n内容（部分）:\n{text}\n\n请以JSON数组格式输出，每个条目包含:\n- concept: 概念/知识点名称\n- explanation: 简要解释（50-150字）\n- importance: high/normal/low\n\n只输出JSON数组，不要其他内容。"}
    ]
    response = call_llm(messages, temperature=0.3)
    try:
        clean = response.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[1].rsplit("```", 1)[0]
        items = json.loads(clean)
    except json.JSONDecodeError:
        return f"知识提取结果解析失败，原始输出:\n{response}"
    saved = 0
    for item in items:
        if isinstance(item, dict) and "concept" in item:
            library_db.add_knowledge_item(doc_id=doc_id, concept=item["concept"], explanation=item.get("explanation", ""), importance=item.get("importance", "normal"))
            saved += 1
    library_db.log_reading(doc_id, "extract_knowledge", f"提取了 {saved} 个知识点")
    return f"✅ 从《{doc['title']}》提取了 {saved} 个知识点:\n\n" + "\n".join([f"{'⭐' if item.get('importance')=='high' else '•'} **{item['concept']}**: {item.get('explanation','')}" for item in items if isinstance(item, dict) and "concept" in item])

def cross_reference(question, top_k=8):
    results = rag_engine.search(question, top_k=top_k)
    if not results:
        return "知识库为空"
    by_doc = {}
    for r in results:
        t = r.get("title", "未知")
        if t not in by_doc:
            by_doc[t] = []
        by_doc[t].append(r["text"])
    context = ""
    for title, texts in by_doc.items():
        context += f"\n\n### 《{title}》\n" + "\n".join(texts[:3])
    messages = [
        {"role": "system", "content": "你是知识融合专家。综合多个文档的内容，给出结构化的分析。\n要求：\n1. 标注每个观点来自哪个文档\n2. 找出文档之间的关联和矛盾\n3. 给出综合结论"},
        {"role": "user", "content": f"多文档参考内容:\n{context}\n\n问题: {question}"}
    ]
    return call_llm(messages, max_tokens=3000)
