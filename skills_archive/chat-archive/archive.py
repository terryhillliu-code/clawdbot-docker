#!/usr/bin/env python3
"""对话归档与检索工具"""

import json
import os
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path

ARCHIVE_DIR = Path("/root/downloads/archives")


def save(title, content, tags=None):
    """保存对话归档"""
    date = datetime.now()
    dir_path = ARCHIVE_DIR / str(date.year) / f"{date.month:02d}"
    dir_path.mkdir(parents=True, exist_ok=True)

    # 文件名：日期_序号_标题
    existing = list(dir_path.glob(f"{date.strftime('%Y-%m-%d')}_*.md"))
    seq = len(existing) + 1
    safe_title = title.replace("/", "-").replace(" ", "_")[:50]
    filename = f"{date.strftime('%Y-%m-%d')}_{seq:02d}_{safe_title}.md"
    filepath = dir_path / filename

    tag_list = [t.strip() for t in tags.split(",")] if tags else []

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(f"- 日期: {date.strftime('%Y-%m-%d %H:%M')}\n")
        if tag_list:
            f.write(f"- 标签: {', '.join(tag_list)}\n")
        f.write(f"\n---\n\n{content}\n")

    # 更新索引
    index_path = dir_path / "index.json"
    entries = []
    if index_path.exists():
        with open(index_path, encoding="utf-8") as f:
            entries = json.load(f)

    entries.append({
        "file": filename,
        "title": title,
        "tags": tag_list,
        "date": date.isoformat(),
    })

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)

    print(f"✅ 已归档: {filepath}")
    print(f"   标题: {title}")
    if tag_list:
        print(f"   标签: {', '.join(tag_list)}")


def search(keyword):
    """按关键词搜索"""
    if not ARCHIVE_DIR.exists():
        print("📭 暂无归档记录")
        return

    results = []

    # 搜索索引
    for index_file in ARCHIVE_DIR.rglob("index.json"):
        with open(index_file, encoding="utf-8") as f:
            entries = json.load(f)
        for entry in entries:
            if keyword.lower() in entry["title"].lower() or \
               keyword.lower() in " ".join(entry.get("tags", [])).lower():
                entry["dir"] = str(index_file.parent)
                results.append(entry)

    # 全文搜索
    for md_file in ARCHIVE_DIR.rglob("*.md"):
        content = md_file.read_text(encoding="utf-8")
        if keyword.lower() in content.lower():
            # 避免重复
            fname = md_file.name
            if not any(r["file"] == fname for r in results):
                results.append({
                    "file": fname,
                    "title": fname,
                    "tags": [],
                    "date": "",
                    "dir": str(md_file.parent),
                    "fulltext_match": True,
                })

    if not results:
        print(f"🔍 未找到包含「{keyword}」的归档")
        return

    print(f"🔍 找到 {len(results)} 条结果：\n")
    for i, r in enumerate(results, 1):
        tag_str = f"  [{', '.join(r['tags'])}]" if r.get("tags") else ""
        match_type = " (全文匹配)" if r.get("fulltext_match") else ""
        print(f"  {i}. {r['title']}{tag_str}{match_type}")
        if r.get("date"):
            print(f"     日期: {r['date'][:10]}")
        print(f"     文件: {r['dir']}/{r['file']}")
        print()


def recent(count=10):
    """列出最近的归档"""
    if not ARCHIVE_DIR.exists():
        print("📭 暂无归档记录")
        return

    all_entries = []
    for index_file in ARCHIVE_DIR.rglob("index.json"):
        with open(index_file, encoding="utf-8") as f:
            entries = json.load(f)
        for entry in entries:
            entry["dir"] = str(index_file.parent)
            all_entries.append(entry)

    # 按日期倒序
    all_entries.sort(key=lambda x: x.get("date", ""), reverse=True)
    show = all_entries[:count]

    if not show:
        print("📭 暂无归档记录")
        return

    print(f"📚 最近 {len(show)} 条归档：\n")
    for i, r in enumerate(show, 1):
        tag_str = f"  [{', '.join(r['tags'])}]" if r.get("tags") else ""
        print(f"  {i}. {r['title']}{tag_str}")
        if r.get("date"):
            print(f"     日期: {r['date'][:10]}")
        print()


def list_by_tag(tag_name):
    """按标签列出"""
    if not ARCHIVE_DIR.exists():
        print("📭 暂无归档记录")
        return

    results = []
    all_tags = set()

    for index_file in ARCHIVE_DIR.rglob("index.json"):
        with open(index_file, encoding="utf-8") as f:
            entries = json.load(f)
        for entry in entries:
            for t in entry.get("tags", []):
                all_tags.add(t)
            if tag_name.lower() in [t.lower() for t in entry.get("tags", [])]:
                entry["dir"] = str(index_file.parent)
                results.append(entry)

    if not results:
        print(f"🏷️ 未找到标签「{tag_name}」的归档")
        if all_tags:
            print(f"   可用标签: {', '.join(sorted(all_tags))}")
        return

    print(f"🏷️ 标签「{tag_name}」共 {len(results)} 条：\n")
    for i, r in enumerate(results, 1):
        print(f"  {i}. {r['title']}")
        if r.get("date"):
            print(f"     日期: {r['date'][:10]}")
        print()


def main():
    parser = argparse.ArgumentParser(description="对话归档工具")
    sub = parser.add_subparsers(dest="command")

    p_save = sub.add_parser("save", help="保存归档")
    p_save.add_argument("--title", required=True, help="标题")
    p_save.add_argument("--content", required=True, help="内容")
    p_save.add_argument("--tags", default="", help="标签，逗号分隔")

    p_search = sub.add_parser("search", help="搜索归档")
    p_search.add_argument("--keyword", required=True, help="关键词")

    p_recent = sub.add_parser("recent", help="最近归档")
    p_recent.add_argument("--count", type=int, default=10, help="显示条数")

    p_tag = sub.add_parser("tag", help="按标签查看")
    p_tag.add_argument("--name", required=True, help="标签名")

    args = parser.parse_args()

    if args.command == "save":
        save(args.title, args.content, args.tags)
    elif args.command == "search":
        search(args.keyword)
    elif args.command == "recent":
        recent(args.count)
    elif args.command == "tag":
        list_by_tag(args.name)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
