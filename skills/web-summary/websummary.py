#!/usr/bin/env python3
"""网页抓取与正文提取"""

import argparse
import re
import subprocess
import json
import os
from datetime import datetime
from pathlib import Path
from html.parser import HTMLParser


class TextExtractor(HTMLParser):
    """从HTML提取正文文本"""

    SKIP_TAGS = {"script", "style", "nav", "header", "footer", "aside",
                 "noscript", "iframe", "svg", "form", "button"}

    def __init__(self):
        super().__init__()
        self.result = []
        self.title = ""
        self.skip_depth = 0
        self.in_title = False
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self.skip_depth += 1
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            attr_dict = dict(attrs)
            name = attr_dict.get("name", attr_dict.get("property", ""))
            content = attr_dict.get("content", "")
            if name and content:
                self.meta[name] = content

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        if tag == "title":
            self.in_title = False
        if tag in ("p", "div", "article", "section", "br", "li", "h1",
                    "h2", "h3", "h4", "h5", "h6", "blockquote", "tr"):
            self.result.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()
        if self.skip_depth == 0:
            text = data.strip()
            if text:
                self.result.append(text + " ")

    def get_text(self):
        raw = "".join(self.result)
        # 清理多余空行
        lines = raw.splitlines()
        cleaned = []
        for line in lines:
            line = line.strip()
            if line:
                cleaned.append(line)
            elif cleaned and cleaned[-1] != "":
                cleaned.append("")
        return "\n".join(cleaned)


def fetch_url(url, timeout=20):
    """用curl抓取网页"""
    try:
        result = subprocess.run(
            ["curl", "-4", "-sfL", "--max-time", str(timeout),
             "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
             "-H", "Accept: text/html,application/xhtml+xml",
             "-H", "Accept-Language: zh-CN,zh;q=0.9,en;q=0.8",
             url],
            capture_output=True, text=True, timeout=timeout + 5
        )
        if result.returncode != 0:
            return None, f"curl 返回码: {result.returncode}"
        return result.stdout, None
    except subprocess.TimeoutExpired:
        return None, "请求超时"
    except Exception as e:
        return None, str(e)


def extract_text(html):
    """从HTML提取正文"""
    extractor = TextExtractor()
    try:
        extractor.feed(html)
    except:
        pass
    return extractor.title, extractor.get_text(), extractor.meta


def fetch_and_display(url, save=False):
    """抓取并显示"""
    print(f"🌐 正在抓取: {url}")
    print()

    html, error = fetch_url(url)
    if error:
        print(f"❌ 抓取失败: {error}")
        return

    title, text, meta = extract_text(html)

    if not text.strip():
        print("⚠️ 未能提取到正文内容（可能是JS渲染页面）")
        return

    # 显示
    if title:
        print(f"📄 标题: {title}")
    desc = meta.get("description", meta.get("og:description", ""))
    if desc:
        print(f"📝 摘要: {desc}")
    print(f"📏 字数: {len(text)}")
    print(f"{'─' * 40}")
    print()

    # 截断过长内容
    max_chars = 8000
    if len(text) > max_chars:
        print(text[:max_chars])
        print(f"\n... (内容过长，已截断，共 {len(text)} 字)")
    else:
        print(text)

    # 保存
    if save:
        save_dir = Path("/root/downloads/web-saves")
        save_dir.mkdir(parents=True, exist_ok=True)
        safe_title = re.sub(r'[^\w\u4e00-\u9fff-]', '_', title or "untitled")[:50]
        date_str = datetime.now().strftime("%Y%m%d_%H%M")
        filename = f"{date_str}_{safe_title}.md"
        filepath = save_dir / filename

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# {title}\n\n")
            f.write(f"- 来源: {url}\n")
            f.write(f"- 抓取时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
            if desc:
                f.write(f"- 摘要: {desc}\n")
            f.write(f"\n---\n\n{text}\n")

        print(f"\n💾 已保存: {filepath}")


def show_meta(url):
    """仅显示元信息"""
    html, error = fetch_url(url, timeout=10)
    if error:
        print(f"❌ 抓取失败: {error}")
        return

    title, text, meta = extract_text(html)

    print(f"📄 标题: {title or '无'}")
    print(f"📏 正文字数: {len(text)}")
    print(f"🏷️ 元信息:")
    for key in ["description", "og:title", "og:description", "og:type",
                 "og:image", "author", "keywords"]:
        if key in meta:
            print(f"   {key}: {meta[key]}")


def main():
    parser = argparse.ArgumentParser(description="网页摘要工具")
    sub = parser.add_subparsers(dest="action")

    p_fetch = sub.add_parser("fetch", help="抓取正文")
    p_fetch.add_argument("--url", required=True, help="网页URL")
    p_fetch.add_argument("--save", action="store_true", help="保存到文件")

    p_meta = sub.add_parser("meta", help="仅元信息")
    p_meta.add_argument("--url", required=True, help="网页URL")

    args = parser.parse_args()

    if args.action == "fetch":
        fetch_and_display(args.url, args.save)
    elif args.action == "meta":
        show_meta(args.url)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
