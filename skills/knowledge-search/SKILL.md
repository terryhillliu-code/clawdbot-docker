---
name: knowledge-search
description: 搜索本地知识库文档，支持语义搜索和关键词搜索
metadata: { "openclaw": { "emoji": "🔍" } }
---

# 知识库搜索

查询本地知识库中的 PDF/Markdown/TXT 文档内容。

## 触发方式
- "在我的文档里搜索 xxx"
- "本地知识库里有没有关于 xxx 的内容"
- "查一下 HBM4 的技术参数"
- "根据文档回答 xxx"
- "搜索知识库"
- "关键词 xxx"

## 使用方法

### 关键词搜索（FTS5 全文索引）
python3 /root/workspace/skills/knowledge-search/search.py keyword --query "HBM4 带宽" --top_k 5

### 语义搜索（向量检索，需要已向量化的文档）
python3 /root/workspace/skills/knowledge-search/search.py vector --query "高带宽内存的最新进展" --top_k 3

### 列出所有已入库文档
python3 /root/workspace/skills/knowledge-search/search.py list

### 查看知识库统计
python3 /root/workspace/skills/knowledge-search/search.py stats

## 输出
- 返回匹配的文档片段，包含书名、章节、相关度评分
- 语义搜索返回向量相似度分数
- 关键词搜索返回 FTS5 匹配分数

## 数据源
- SQLite: /root/library/klib.db (FTS5 全文索引)
- ChromaDB: /root/downloads/knowledge-library/chromadb (向量存储, bge-large-zh-v1.5, 1024维)

## 注意事项
- keyword 模式基于 SQLite FTS5，不需要向量化的文档即可搜索
- vector 模式需要文档已向量化到 ChromaDB
- 优先使用 keyword 模式进行快速搜索