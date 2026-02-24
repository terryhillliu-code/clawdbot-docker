---
name: knowledge-base
description: 向量语义知识库 - 中文优化 RAG，支持增量同步和自动监控
metadata: { "openclaw": { "emoji": "🧠" } }
---

# 向量语义知识库 (RAG) - 中文优化版

基于 ChromaDB + 多语言嵌入模型的语义检索知识库，针对中文长文本优化。

## 🎯 核心特性

- ✅ **中文优化嵌入模型** - paraphrase-multilingual-MiniLM-L12-v2
- ✅ **中文长文本分块** - 智能段落分割，保持上下文连贯
- ✅ **增量同步** - 仅导入新文件和修改过的文件
- ✅ **自动监控** - fswatch 实时监控文件变化
- ✅ **离线模式** - 模型预下载，无需网络

## 📁 目录结构

```
~/KnowledgeBase/          # 宿主机知识库目录（挂载点）
  └── *.md, *.txt, *.pdf  # 放入文件自动同步

/root/downloads/rag-kb/   # 容器内 RAG 数据存储
  └── chromadb/           # ChromaDB 向量数据库
```

## 🚀 使用方法

### 导入文档

```bash
# 导入单个文件
python3 /root/workspace/skills/knowledge-base/rag.py import --file "/root/KnowledgeBase/文档.md"

# 导入整个目录
python3 /root/workspace/skills/knowledge-base/rag.py import-dir --dir "/root/KnowledgeBase/"

# 增量同步（推荐）
python3 /root/workspace/skills/knowledge-base/rag.py incremental --dir "/root/KnowledgeBase/"
```

### 语义搜索

```bash
# 中文语义搜索
python3 /root/workspace/skills/knowledge-base/rag.py search --query "人工智能的发展趋势" --top 5

# 英文搜索
python3 /root/workspace/skills/knowledge-base/rag.py search --query "machine learning basics" --top 5
```

### 管理命令

```bash
# 列出所有文档
python3 /root/workspace/skills/knowledge-base/rag.py list

# 统计信息
python3 /root/workspace/skills/knowledge-base/rag.py stats

# 删除文档
python3 /root/workspace/skills/knowledge-base/rag.py remove --name "文档名.md"

# 测试连接
python3 /root/workspace/skills/knowledge-base/rag.py test
```

## 🔍 触发方式（对话）

- "导入文档 <路径>"
- "在知识库中搜索 <问题>"
- "知识库里有什么"
- "增量同步知识库"
- "测试 RAG 配置"

## 📊 输出格式

搜索结果返回 JSON，包含：
- `rank` - 排名
- `source` - 来源文件
- `similarity` - 相似度评分 (0-1)
- `text` - 相关文本片段
- `chunk` - 文本块索引

## 🔄 自动同步（macOS 宿主机）

在 **macOS 宿主机** 上运行监控脚本：

```bash
# 安装依赖
brew install fswatch

# 运行监控脚本
cd /root/workspace/skills/knowledge-base/
./rag-sync.sh monitor

# 或安装为开机自启
./rag-sync.sh install

# 查看状态
./rag-sync.sh status
```

监控脚本功能：
- 实时监控 `~/KnowledgeBase` 目录
- 文件变化时自动触发增量同步
- 防抖处理避免重复同步
- 支持 LaunchAgent 开机自启

## 🧪 测试验证

```bash
# 完整测试套件
python3 /root/workspace/skills/knowledge-base/rag-test.py

# 单项测试
python3 /root/workspace/skills/knowledge-base/rag-test.py --single mount     # 挂载测试
python3 /root/workspace/skills/knowledge-base/rag-test.py --single file     # 文件读取
python3 /root/workspace/skills/knowledge-base/rag-test.py --single database # 数据库
python3 /root/workspace/skills/knowledge-base/rag-test.py --single model    # 模型加载
python3 /root/workspace/skills/knowledge-base/rag-test.py --single retrieval # 中文检索
```

## ⚙️ 配置参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `CHUNK_SIZE` | 1000 | 文本块大小（字符） |
| `CHUNK_OVERLAP` | 250 | 块间重叠（保持上下文） |
| `EMBEDDING_MODEL` | paraphrase-multilingual-MiniLM-L12-v2 | 嵌入模型 |
| `SIMILARITY_METRIC` | cosine | 相似度计算（余弦） |

## 📝 Docker 挂载配置

确保容器启动时挂载知识库目录：

```bash
docker run -d \
  --name openclaw \
  -v $HOME/KnowledgeBase:/root/KnowledgeBase \
  -v /root/downloads/rag-kb:/root/downloads/rag-kb \
  openclaw:latest
```

或在 `docker-compose.yml` 中：

```yaml
services:
  openclaw:
    volumes:
      - $HOME/KnowledgeBase:/root/KnowledgeBase
      - ./rag-kb:/root/downloads/rag-kb
```

## 🛠️ 故障排查

### 目录未挂载
```bash
# 容器内检查
docker exec openclaw ls -la /root/KnowledgeBase

# 如果为空，检查启动参数是否有 -v 挂载
```

### 模型加载失败
```bash
# 检查是否离线模式
docker exec openclaw python3 -c "import os; print(os.environ.get('SENTENCE_TRANSFORMERS_OFFLINE'))"

# 手动下载模型
docker exec -it openclaw python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
```

### 中文检索效果差
- 增加 `CHUNK_SIZE` 到 1500-2000
- 增加 `CHUNK_OVERLAP` 到 300-400
- 确保查询语句完整（避免过短）

## 📚 支持的文件格式

- **文本**: `.txt`, `.md`, `.markdown`, `.rst`
- **数据**: `.csv`, `.json`, `.yaml`, `.yml`
- **代码**: `.py`, `.js`, `.sh`
- **文档**: `.pdf` (需安装 `pdftotext`), `.docx` (需安装 `pandoc`)

## 🔗 相关文件

- `rag.py` - 主程序（中文优化版）
- `rag-test.py` - 测试套件
- `rag-sync.sh` - 自动同步脚本（macOS 宿主机）
- `rag-test-skill.md` - 测试 Skill 定义
