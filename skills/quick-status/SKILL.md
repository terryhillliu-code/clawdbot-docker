---
name: quick-status
description: 一句话查看系统状态，包含容器、API、磁盘、用量
metadata: { "openclaw": { "emoji": "📊" } }
---

# 系统状态速查

当用户说"系统状态"、"状态"、"/status"时使用此技能。

## 使用方法

### 完整状态
python3 /root/workspace/skills/quick-status/status.py all
##仅查磁盘
python3 /root/workspace/skills/quick-status/status.py disk
##仅查API连通性
python3 /root/workspace/skills/quick-status/status.py api
##仅查技能数量
python3 /root/workspace/skills/quick-status/status.py skills
##输出
将结果直接展示给用户，不需要额外解释。
