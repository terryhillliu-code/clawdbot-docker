---
name: full-search
description: 全文检索，快速搜索所有本地文档、笔记、归档内容
metadata: { "openclaw": { "emoji": "🔎" } }
---

# 全文检索

当用户说"搜索所有文件中的xxx"、"全文搜索"、"在我的文档里找xxx"时使用此技能。

## 使用方法

### 搜索所有目录
python3 /root/workspace/skills/full-search/search.py find --query "关键词"
##搜索指定目录
python3 /root/workspace/skills/full-search/search.py find --query "关键词" --dir /root/downloads
##搜索指定文件类型
python3 /root/workspace/skills/full-search/search.py find --query "Docker" --type md
##显示匹配上下文（前后各2行）
python3 /root/workspace/skills/full-search/search.py find --query "关键词" --context 2
##列出可搜索的目录和文件统计
python3 /root/workspace/skills/full-search/search.py index
说明
底层使用 ripgrep(rg)，速度极快
自动搜索下载、归档、项目笔记、知识库等目录
支持中英文混合搜索
