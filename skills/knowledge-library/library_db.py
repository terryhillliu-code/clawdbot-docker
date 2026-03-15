import sqlite3, json, time, uuid, os
from config import DB_PATH

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            doc_id TEXT PRIMARY KEY, title TEXT NOT NULL, author TEXT DEFAULT '',
            file_path TEXT, file_type TEXT, file_size INTEGER DEFAULT 0,
            category TEXT DEFAULT '未分类', description TEXT DEFAULT '',
            total_chunks INTEGER DEFAULT 0, total_chars INTEGER DEFAULT 0,
            language TEXT DEFAULT 'zh', created_at REAL, updated_at REAL, status TEXT DEFAULT 'active'
        );
        CREATE TABLE IF NOT EXISTS tags (doc_id TEXT, tag TEXT, PRIMARY KEY (doc_id, tag));
        CREATE TABLE IF NOT EXISTS reading_log (id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, action TEXT, detail TEXT, timestamp REAL);
        CREATE TABLE IF NOT EXISTS notes (note_id TEXT PRIMARY KEY, doc_id TEXT, content TEXT, note_type TEXT DEFAULT 'manual', created_at REAL);
        CREATE TABLE IF NOT EXISTS knowledge_items (item_id TEXT PRIMARY KEY, doc_id TEXT, concept TEXT, explanation TEXT, importance TEXT DEFAULT 'normal', created_at REAL);
    """)
    conn.commit()
    conn.close()

init_db()

def add_document(title, file_path="", file_type="", category="未分类", author="", description="", tags=None):
    doc_id = str(uuid.uuid4())[:8]
    now = time.time()
    file_size = os.path.getsize(file_path) if file_path and os.path.exists(file_path) else 0
    conn = get_conn()
    conn.execute("INSERT INTO documents (doc_id, title, author, file_path, file_type, file_size, category, description, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (doc_id, title, author, file_path, file_type, file_size, category, description, now, now))
    if tags:
        for tag in tags:
            conn.execute("INSERT OR IGNORE INTO tags (doc_id, tag) VALUES (?, ?)", (doc_id, tag.strip()))
    conn.commit()
    conn.close()
    return doc_id

def update_chunks_info(doc_id, total_chunks, total_chars):
    conn = get_conn()
    conn.execute("UPDATE documents SET total_chunks=?, total_chars=?, updated_at=? WHERE doc_id=?", (total_chunks, total_chars, time.time(), doc_id))
    conn.commit()
    conn.close()

def list_documents(category=None, tag=None, status="active"):
    conn = get_conn()
    query = "SELECT d.*, GROUP_CONCAT(t.tag) as tags FROM documents d LEFT JOIN tags t ON d.doc_id = t.doc_id WHERE d.status=?"
    params = [status]
    if category:
        query += " AND d.category=?"
        params.append(category)
    query += " GROUP BY d.doc_id ORDER BY d.created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_document(doc_id):
    conn = get_conn()
    row = conn.execute("SELECT d.*, GROUP_CONCAT(t.tag) as tags FROM documents d LEFT JOIN tags t ON d.doc_id = t.doc_id WHERE d.doc_id=? GROUP BY d.doc_id", (doc_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def delete_document(doc_id):
    conn = get_conn()
    conn.execute("UPDATE documents SET status='deleted', updated_at=? WHERE doc_id=?", (time.time(), doc_id))
    conn.commit()
    conn.close()

def add_tags(doc_id, tags):
    conn = get_conn()
    for tag in tags:
        conn.execute("INSERT OR IGNORE INTO tags (doc_id, tag) VALUES (?, ?)", (doc_id, tag.strip()))
    conn.commit()
    conn.close()

def add_note(doc_id, content, note_type="manual"):
    note_id = str(uuid.uuid4())[:8]
    conn = get_conn()
    conn.execute("INSERT INTO notes (note_id, doc_id, content, note_type, created_at) VALUES (?, ?, ?, ?, ?)", (note_id, doc_id, content, note_type, time.time()))
    conn.commit()
    conn.close()
    return note_id

def add_knowledge_item(doc_id, concept, explanation, importance="normal"):
    item_id = str(uuid.uuid4())[:8]
    conn = get_conn()
    conn.execute("INSERT INTO knowledge_items (item_id, doc_id, concept, explanation, importance, created_at) VALUES (?, ?, ?, ?, ?, ?)", (item_id, doc_id, concept, explanation, importance, time.time()))
    conn.commit()
    conn.close()
    return item_id

def get_notes(doc_id=None):
    conn = get_conn()
    if doc_id:
        rows = conn.execute("SELECT * FROM notes WHERE doc_id=? ORDER BY created_at DESC", (doc_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM notes ORDER BY created_at DESC LIMIT 50").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_knowledge_items(doc_id=None):
    conn = get_conn()
    if doc_id:
        rows = conn.execute("SELECT * FROM knowledge_items WHERE doc_id=? ORDER BY created_at DESC", (doc_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM knowledge_items ORDER BY created_at DESC LIMIT 100").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def log_reading(doc_id, action, detail=""):
    conn = get_conn()
    conn.execute("INSERT INTO reading_log (doc_id, action, detail, timestamp) VALUES (?, ?, ?, ?)", (doc_id, action, detail, time.time()))
    conn.commit()
    conn.close()

def get_stats():
    conn = get_conn()
    stats = {}
    stats['total_docs'] = conn.execute("SELECT COUNT(*) FROM documents WHERE status='active'").fetchone()[0]
    stats['total_chunks'] = conn.execute("SELECT COALESCE(SUM(total_chunks),0) FROM documents WHERE status='active'").fetchone()[0]
    stats['total_chars'] = conn.execute("SELECT COALESCE(SUM(total_chars),0) FROM documents WHERE status='active'").fetchone()[0]
    stats['total_notes'] = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    stats['total_knowledge'] = conn.execute("SELECT COUNT(*) FROM knowledge_items").fetchone()[0]
    stats['categories'] = [r[0] for r in conn.execute("SELECT DISTINCT category FROM documents WHERE status='active'").fetchall()]
    stats['all_tags'] = [r[0] for r in conn.execute("SELECT DISTINCT tag FROM tags WHERE doc_id IN (SELECT doc_id FROM documents WHERE status='active')").fetchall()]
    conn.close()
    return stats

def get_vectorization_progress_by_category():
    """按分类获取向量化进度"""
    conn = get_conn()
    cursor = conn.execute("SELECT category, COUNT(*) as doc_count, COALESCE(SUM(total_chunks), 0) as total_chunks FROM documents WHERE status='active' GROUP BY category")
    stats = {}
    for row in cursor.fetchall():
        stats[row['category']] = {'doc_count': row['doc_count'], 'total_chunks': row['total_chunks']}
    conn.close()
    return stats
