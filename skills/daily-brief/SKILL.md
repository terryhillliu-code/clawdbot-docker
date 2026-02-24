---
name: daily-brief
description: 生成每日简报，包含天气、科技新闻、HackerNews热帖
metadata: { "openclaw": { "emoji": "📰" } }
---

# 每日简报

当用户说"今日简报"、"早报"、"今天有什么新闻"时使用此技能。

## 使用方法

### 获取完整简报
python3 /root/workspace/skills/daily-brief/brief.py all
仅获取天气（城市用英文名）
python3 /root/workspace/skills/daily-brief/brief.py weather --city shanghai
仅获取 HackerNews
python3 /root/workspace/skills/daily-brief/brief.py hackernews --count 10
仅获取科技新闻
python3 /root/workspace/skills/daily-brief/brief.py tech
常用城市名
上海=shanghai, 北京=beijing, 深圳=shenzhen, 杭州=hangzhou, 广州=guangzhou
输出格式
将结果整理为简洁的中文简报，包含日期和各板块内容，直接展示给用户。
