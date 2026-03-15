---
name: knowledge-library
description: 本地知识库管理 - 支持 SQLite 全文检索和 ChromaDB 向量检索
metadata: { "openclaw": { "emoji": "📚" } }
---

# 本地知识库

查询和管理本地知识库中的 PDF/Markdown/TXT 文档内容。

## 数据源
- SQLite: /root/library/klib.db (FTS5 全文索引)
- ChromaDB: /root/downloads/knowledge-library/chromadb (向量存储, bge-large-zh-v1.5, 1024维)

## 触发方式

**强烈推荐**（以下短语会准确触发此 Skill）：
- "查阅我的文档"
- "本地知识库搜索"
- "在我的文档里搜索"
- "知识库里有没有"
- "查一下 xxx 的内容"
- "根据文档回答"
- "知识库有什么书"
- "列出知识库"
- "搜索 xxx"

其他：
- "导入文档"
- "知识库统计"
- "向量检索"

## 命令行用法

```bash
# 列出所有文档
python3 /root/workspace/skills/knowledge-library/run.py list

# 搜索（自动选择向量 or 全文）
python3 /root/workspace/skills/knowledge-library/run.py search "查询内容" --top_k 5

# 向量搜索（语义检索）
python3 /root/workspace/skills/knowledge-library/run.py search "高带宽内存的最新进展" --top_k 3

# 关键词搜索（FTS5 全文）
python3 /root/workspace/skills/knowledge-library/run.py search "HBM4 带宽" --top_k 5

# 查看知识库统计
python3 /root/workspace/skills/knowledge-library/run.py stats

# 问答（基于文档内容）
python3 /root/workspace/skills/knowledge-library/run.py ask "什么是 RAG"

# 文档摘要
python3 /root/workspace/skills/knowledge-library/run.py summarize <doc_id> [--style brief|detailed]

# 导出知识图谱
python3 /root/workspace/skills/knowledge-library/run.py knowledge-map
```

## 输出
- 搜索返回匹配的文档片段，包含书名、章节、相关度评分
- 向量搜索返回相似度分数 (0-1)
- 关键词搜索返回 FTS5 匹配分数

## 注意事项
- 此 Skill 访问的是 /root/library/klib.db（宿主机 ~/Documents/Library/klib.db 的只读挂载）
- 向量检索需要文档已向量化
- 全文检索基于 SQLite FTS5

---

**合并说明**：原 knowledge-base 已整合到此 Skill 中。