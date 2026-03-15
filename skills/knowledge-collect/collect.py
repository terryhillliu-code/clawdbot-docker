#!/usr/bin/env python3
"""
knowledge-collect: 收录网页到知识库
复用 web-summary 的抓取能力，保存到 knowledge-inbox
"""

import argparse
import json
import os
import re
import sys
import subprocess
from datetime import datetime
from pathlib import Path

# 路径配置
INBOX_DIR = Path("/root/knowledge-inbox/unsorted")
WEBSUMMARY_PATH = "/root/workspace/skills/web-summary/websummary.py"


def fetch_webpage(url: str) -> dict:
    """调用 websummary.py 抓取网页内容"""
    try:
        result = subprocess.run(
            ["python3", WEBSUMMARY_PATH, "fetch", "--url", url],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            return {"error": f"抓取失败: {result.stderr.strip()}"}

        output = result.stdout.strip()

        # 解析 websummary.py 输出格式:
        # 🌐 正在抓取: URL
        # 📄 标题: xxx
        # 📏 字数: xxx
        # ─────────────────────
        # 正文内容

        title = None
        content = None

        for line in output.split("\n"):
            if line.startswith("📄 标题: "):
                title = line.replace("📄 标题: ", "").strip()
            elif line.startswith("📏 字数: "):
                # 跳过字数行
                pass
            elif line.startswith("─") or line.startswith("🌐"):
                # 跳过分割线和状态行
                pass
            elif title and not content and line.strip():
                # 从标题后的第一行开始是正文
                content_start = output.find(line)
                content = output[content_start:].strip()
                break

        # 备用：如果没解析到，尝试提取整个正文（跳过前4行）
        if not content:
            lines = output.split("\n")
            if len(lines) > 4:
                content = "\n".join(lines[4:]).strip()

        if not title:
            title = "无标题"

        if not content:
            return {"error": "正文内容为空"}

        return {
            "title": title,
            "content": content,
            "word_count": len(content)
        }

    except subprocess.TimeoutExpired:
        return {"error": "抓取超时(30s)"}
    except Exception as e:
        return {"error": f"抓取异常: {str(e)}"}


def sanitize_filename(title: str) -> str:
    """生成安全文件名"""
    # 移除不安全字符
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', title)
    # 截断
    name = name[:80].strip()
    if not name:
        name = "untitled"
    return name


def save_to_inbox(url: str, title: str, content: str, tags: str = "") -> str:
    """保存到 knowledge-inbox/unsorted/"""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{sanitize_filename(title)}_{timestamp}.md"
    filepath = INBOX_DIR / filename

    # 构建 Markdown 文件
    md_content = f"""---
title: "{title}"
url: "{url}"
collected_at: "{datetime.now().isoformat()}"
tags: [{tags}]
status: unprocessed
---

# {title}

> 来源: {url}
> 收录时间: {datetime.now().strftime("%Y-%m-%d %H:%M")}

{content}
"""

    filepath.write_text(md_content, encoding="utf-8")
    return str(filepath)


def main():
    parser = argparse.ArgumentParser(description="收录网页到知识库")
    parser.add_argument("--url", required=True, help="要收录的URL")
    parser.add_argument("--tags", default="", help="标签,逗号分隔")
    parser.add_argument("--summary", action="store_true", help="生成AI摘要(预留)")

    args = parser.parse_args()

    # Step 1: 抓取
    result = fetch_webpage(args.url)
    if "error" in result:
        print(json.dumps({
            "status": "error",
            "message": result["error"]
        }, ensure_ascii=False))
        sys.exit(1)

    # Step 2: 保存
    filepath = save_to_inbox(
        url=args.url,
        title=result["title"],
        content=result["content"],
        tags=args.tags
    )

    # Step 3: 输出结果
    output = {
        "status": "ok",
        "title": result["title"],
        "file": filepath,
        "word_count": result["word_count"]
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
