---
name: chat-archive
description: 归档重要对话并支持检索历史记录
metadata: { "openclaw": { "emoji": "📚" } }
---

# 对话归档与检索

当用户想保存当前对话内容或搜索历史记录时使用此技能。

## 触发方式
- "归档这段对话" / "保存这次讨论"
- "搜索历史：<关键词>"
- "最近的归档" / "归档列表"

## 使用方法

### 归档对话
用户说"归档这段对话"时，将对话摘要保存。需要以下信息：
- 标题（用户提供或从对话内容自动生成）
- 标签（可选）
- 对话摘要内容

###执行命令：
python3 /root/workspace/skills/chat-archive/archive.py save --title "标题" --tags "标签1,标签2" --content "对话摘要内容"
###搜索历史
用户说"搜索历史：Docker"时，按关键词检索。

###执行命令：
python3 /root/workspace/skills/chat-archive/archive.py search --keyword "关键词"
###查看最近归档
用户说"最近的归档"时，列出最近的记录。
###执行命令：
python3 /root/workspace/skills/chat-archive/archive.py recent --count 10
###按标签查看
###执行命令：
python3 /root/workspace/skills/chat-archive/archive.py tag --name "标签名"
###存储位置
所有归档保存在 /root/downloads/archives/ 目录下，按年/月组织。
