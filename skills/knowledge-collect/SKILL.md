---
name: knowledge-collect
description: 收录网页文章到个人知识库。抓取URL内容，生成摘要，保存到knowledge-inbox待分类。
metadata:
  openclaw:
    emoji: "📥"
---

# knowledge-collect — 网页收录到知识库

## 触发方式

用户说以下类似的话时应调用此 Skill：
- "收录这篇文章 https://..."
- "把这个网页存到知识库 https://..."
- "帮我保存这个链接 https://..."
- "/收录 https://..."

## 使用方法

```bash
cd /root/workspace/skills/knowledge-collect
python3 collect.py --url "https://example.com"
python3 collect.py --url "https://example.com" --tags "AI,论文"
python3 collect.py --url "https://example.com" --summary   # 生成AI摘要
```

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| --url | 是 | 要收录的网页URL |
| --tags | 否 | 标签，逗号分隔 |
| --summary | 否 | 是否生成AI摘要（默认否，仅保存原文） |

## 输出

成功时输出 JSON：
```json
{
  "status": "ok",
  "title": "文章标题",
  "file": "/root/knowledge-inbox/unsorted/xxx.md",
  "word_count": 3500
}
```

失败时输出：
```json
{
  "status": "error",
  "message": "错误原因"
}
```

## 依赖

- 复用 web-summary Skill 的 websummary.py 做网页抓取
- 写入 /root/knowledge-inbox/unsorted/（需挂载）
