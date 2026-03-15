import os, re, shutil, json
from config import ORIGINALS_DIR, TEXTS_DIR, CHUNK_SIZE, CHUNK_OVERLAP, MIN_CHUNK_SIZE

def parse_pdf(file_path):
    import fitz
    doc = fitz.open(file_path)
    metadata = {"title": doc.metadata.get("title", "") or os.path.basename(file_path), "author": doc.metadata.get("author", ""), "pages": len(doc), "file_type": "pdf"}
    chapters = []
    current_text = []
    current_chapter = "正文"
    for page in doc:
        text = page.get_text("text")
        if not text.strip():
            continue
        for line in text.split('\n'):
            stripped = line.strip()
            if _is_chapter_heading(stripped):
                if current_text:
                    chapters.append({"title": current_chapter, "text": '\n'.join(current_text)})
                current_chapter = stripped
                current_text = []
            elif stripped:
                current_text.append(stripped)
    if current_text:
        chapters.append({"title": current_chapter, "text": '\n'.join(current_text)})
    doc.close()
    if not chapters:
        chapters = [{"title": "全文", "text": ""}]
    full_text = '\n\n'.join([c["text"] for c in chapters])
    return full_text, chapters, metadata

def parse_epub(file_path):
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup
    book = epub.read_epub(file_path)
    metadata = {"title": book.get_metadata('DC', 'title')[0][0] if book.get_metadata('DC', 'title') else os.path.basename(file_path), "author": book.get_metadata('DC', 'creator')[0][0] if book.get_metadata('DC', 'creator') else "", "file_type": "epub"}
    chapters = []
    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        soup = BeautifulSoup(item.get_content(), 'html.parser')
        text = soup.get_text(separator='\n', strip=True)
        if text.strip() and len(text.strip()) > 50:
            heading = soup.find(['h1', 'h2', 'h3'])
            title = heading.get_text(strip=True) if heading else f"章节_{len(chapters)+1}"
            chapters.append({"title": title, "text": text})
    full_text = '\n\n'.join([c["text"] for c in chapters])
    metadata["pages"] = len(chapters)
    return full_text, chapters, metadata

def parse_markdown(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    metadata = {"title": os.path.basename(file_path).rsplit('.', 1)[0], "author": "", "file_type": "markdown"}
    chapters = []
    sections = re.split(r'^(#{1,3}\s+.+)$', content, flags=re.MULTILINE)
    current_title = "概述"
    current_text = []
    for part in sections:
        if re.match(r'^#{1,3}\s+', part):
            if current_text:
                chapters.append({"title": current_title, "text": '\n'.join(current_text).strip()})
            current_title = part.strip('#').strip()
            current_text = []
        elif part.strip():
            current_text.append(part.strip())
    if current_text:
        chapters.append({"title": current_title, "text": '\n'.join(current_text).strip()})
    if not chapters:
        chapters = [{"title": "全文", "text": content}]
    metadata["pages"] = len(chapters)
    return content, chapters, metadata

def parse_txt(file_path):
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    metadata = {"title": os.path.basename(file_path).rsplit('.', 1)[0], "author": "", "file_type": "txt", "pages": 1}
    chapters = [{"title": "全文", "text": content}]
    return content, chapters, metadata

def smart_chunk(text, max_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if not text or len(text.strip()) < MIN_CHUNK_SIZE:
        return []
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    chunks = []
    current_chunk = []
    current_size = 0
    chunk_index = 0
    for para in paragraphs:
        para_size = len(para)
        if current_size + para_size > max_size:
            if current_chunk:
                chunk_text = '\n\n'.join(current_chunk)
                chunks.append({"text": chunk_text, "index": chunk_index, "char_count": len(chunk_text)})
                chunk_index += 1
            current_chunk = [para]
            current_size = para_size
        else:
            current_chunk.append(para)
            current_size += para_size
    if current_chunk:
        chunk_text = '\n\n'.join(current_chunk)
        if len(chunk_text) >= MIN_CHUNK_SIZE:
            chunks.append({"text": chunk_text, "index": chunk_index, "char_count": len(chunk_text)})
    return chunks

def ingest_file(file_path, title=None, category="未分类", tags=None, author=""):
    if not os.path.exists(file_path):
        return None, f"文件不存在: {file_path}"
    ext = os.path.splitext(file_path)[1].lower()
    parsers = {'.pdf': parse_pdf, '.epub': parse_epub, '.md': parse_markdown, '.markdown': parse_markdown, '.txt': parse_txt, '.text': parse_txt}
    parser = parsers.get(ext)
    if not parser:
        return None, f"不支持的文件类型: {ext}"
    try:
        full_text, chapters, metadata = parser(file_path)
    except Exception as e:
        return None, f"解析失败: {str(e)}"
    if not full_text.strip():
        return None, "文件内容为空"
    if not title:
        title = metadata.get("title", os.path.basename(file_path))
    if not author:
        author = metadata.get("author", "")
    dest_path = os.path.join(ORIGINALS_DIR, os.path.basename(file_path))
    if os.path.abspath(file_path) != os.path.abspath(dest_path):
        shutil.copy2(file_path, dest_path)
    all_chunks = []
    for chapter in chapters:
        chapter_chunks = smart_chunk(chapter["text"])
        for chunk in chapter_chunks:
            chunk["chapter"] = chapter["title"]
        all_chunks.extend(chapter_chunks)
    import library_db
    doc_id = library_db.add_document(title=title, file_path=dest_path, file_type=ext.strip('.'), category=category, author=author, tags=tags, description=f"{len(chapters)} 章节, {len(all_chunks)} 块")
    text_path = os.path.join(TEXTS_DIR, f"{doc_id}.txt")
    with open(text_path, 'w', encoding='utf-8') as f:
        f.write(full_text)
    chapters_path = os.path.join(TEXTS_DIR, f"{doc_id}_chapters.json")
    with open(chapters_path, 'w', encoding='utf-8') as f:
        json.dump(chapters, f, ensure_ascii=False, indent=2)
    library_db.update_chunks_info(doc_id, len(all_chunks), len(full_text))
    library_db.log_reading(doc_id, "ingest", f"解析完成: {len(all_chunks)} 块")
    return {"doc_id": doc_id, "title": title, "author": author, "file_type": ext.strip('.'), "chapters": len(chapters), "chunks": len(all_chunks), "total_chars": len(full_text), "category": category, "tags": tags or [], "all_chunks": all_chunks}, None

def _is_chapter_heading(text):
    if not text or len(text) > 50 or len(text) < 2:
        return False
    patterns = [r'^第[一二三四五六七八九十百千\d]+[章节篇部回]', r'^Chapter\s+\d+', r'^CHAPTER\s+\d+', r'^\d+[\.、]\s*[^\d]']
    return any(re.match(p, text) for p in patterns)
