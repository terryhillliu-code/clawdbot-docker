---
name: project-notes
description: 按项目组织笔记、决策记录和待办事项
metadata: { "openclaw": { "emoji": "📝" } }
---

# 项目笔记

当用户想记录项目相关的笔记、决策或待办事项时使用此技能。

## 触发方式
- "记录到项目 xxx：内容"
- "查看项目 xxx 的笔记"
- "项目列表"
- "给项目 xxx 添加待办：内容"

## 使用方法

### 创建项目
python3 /root/workspace/skills/project-notes/notes.py create --name "项目名"
##添加笔记
python3 /root/workspace/skills/project-notes/notes.py add --project "项目名" --type note --content "笔记内容"
##添加决策记录
python3 /root/workspace/skills/project-notes/notes.py add --project "项目名" --type decision --content "决策内容"
##添加待办
python3 /root/workspace/skills/project-notes/notes.py add --project "项目名" --type todo --content "待办内容"
##完成待办
python3 /root/workspace/skills/project-notes/notes.py done --project "项目名" --index 1
##查看项目笔记
python3 /root/workspace/skills/project-notes/notes.py show --project "项目名"
##查看所有项目
python3 /root/workspace/skills/project-notes/notes.py list
###存储位置
所有笔记保存在 /root/downloads/projects/ 目录下。
