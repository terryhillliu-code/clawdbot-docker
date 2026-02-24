---
name: scheduler
description: 定时任务管理，支持定时提醒、周期执行命令
metadata: { "openclaw": { "emoji": "⏰" } }
---

# 定时任务

当用户想设置定时提醒或周期性任务时使用此技能。

## 触发方式
- "3小时后提醒我开会"
- "每天早上9点发简报"
- "查看定时任务"
- "取消任务 <id>"

## 使用方法

### 添加一次性提醒（相对时间）
```bash
python3 /root/workspace/skills/scheduler/scheduler.py add --type once --time "3h" --message "开会提醒"
支持: 30m（分钟）、3h（小时）、1d（天）

##添加一次性提醒（绝对时间）
python3 /root/workspace/skills/scheduler/scheduler.py add --type once --time "2026-02-13 09:00" --message "开会提醒"
##添加每日任务
python3 /root/workspace/skills/scheduler/scheduler.py add --type daily --time "09:00" --message "发送每日简报" --cmd "python3 /root/workspace/skills/daily-brief/brief.py all"
##添加每周任务（--day 1=周一 ... 7=周日）
python3 /root/workspace/skills/scheduler/scheduler.py add --type weekly --day 5 --time "18:00" --message "周五备份"
##查看所有任务
python3 /root/workspace/skills/scheduler/scheduler.py list
##检查到期提醒
python3 /root/workspace/skills/scheduler/scheduler.py check
##取消任务
python3 /root/workspace/skills/scheduler/scheduler.py remove --id <任务id>
