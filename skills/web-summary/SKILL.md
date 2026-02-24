---
name: web-summary
description: 抓取网页内容并提取正文，供AI总结分析
metadata: { "openclaw": { "emoji": "🌐" } }
---

# 网页摘要

当用户给出一个URL并要求总结、分析、翻译网页内容时使用此技能。

## 触发方式
- "总结一下这个网页 https://..."
- "帮我看看这篇文章 https://..."
- "抓取这个页面的内容 https://..."

## 使用方法

### 抓取并提取正文
python3 /root/workspace/skills/web-summary/websummary.py fetch --url "https://example.com/article"
##抓取并保存到文件
python3 /root/workspace/skills/web-summary/websummary.py fetch --url "https://example.com" --save
##仅提取标题和元信息
python3 /root/workspace/skills/web-summary/websummary.py meta --url "https://example.com"
##输出
脚本会输出网页的标题和正文文本。拿到正文后，请根据用户要求进行总结、翻译或分析。
