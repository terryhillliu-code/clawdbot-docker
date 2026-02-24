# WeChat Collector Skill

## Description
Collects WeChat official account articles, extracts content and images, and saves them to a structured /data directory.

## Usage
`收藏文章 <url>` - Download and save the article.

## Implementation
This skill uses a custom Python script to parse WeChat articles.

```bash
cd /root/.clawdbot/agents/main/agent/skills/wechat-collector && uv run python universal_collector.py "$1"
```
