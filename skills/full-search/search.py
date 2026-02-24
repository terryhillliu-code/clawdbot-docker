#!/usr/bin/env python3
"""全文检索 - 基于ripgrep"""

import subprocess
import argparse
import os
from pathlib import Path

# 默认搜索目录
SEARCH_DIRS = [
    "/root/downloads",
    "/root/workspace",
    "/root/arxiv_papers",
    "/root/clawd/canvas",
]


def find(query, search_dir=None, file_type=None, context=0, max_results=30):
    """全文搜索"""
    dirs = [search_dir] if search_dir else [d for d in SEARCH_DIRS if os.path.exists(d)]

    if not dirs:
        print("📭 没有可搜索的目录")
        return

    # 检查 rg 是否可用
    rg_available = subprocess.run(
        ["which", "rg"], capture_output=True
    ).returncode == 0

    total_matches = 0

    for d in dirs:
        if not os.path.exists(d):
            continue

        if rg_available:
            cmd = ["rg", "--color=never", "-n", "-i", "--max-count=5",
                   f"--max-filesize=10M"]
            if context > 0:
                cmd.extend(["-C", str(context)])
            if file_type:
                cmd.extend(["-t", file_type] if file_type in ["py", "js", "md", "txt", "json", "yaml", "sh"]
                           else ["-g", f"*.{file_type}"])
            cmd.extend([query, d])
        else:
            # fallback 到 grep
            cmd = ["grep", "-rni", "--color=never", f"--max-count=5",
                   f"--include=*.{file_type}" if file_type else "",
                   query, d]
            cmd = [c for c in cmd if c]  # 去空

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30
            )
            output = result.stdout.strip()
            if output:
                lines = output.splitlines()
                match_count = len([l for l in lines if l and not l.startswith("--")])
                total_matches += match_count

                # 简化路径显示
                display = output
                for prefix in SEARCH_DIRS:
                    display = display.replace(prefix + "/", "")

                if total_matches <= max_results:
                    print(display)
                    print()
        except subprocess.TimeoutExpired:
            print(f"⚠️ 搜索 {d} 超时")
        except Exception as e:
            print(f"⚠️ 搜索 {d} 出错: {e}")

    if total_matches == 0:
        print(f"🔍 未找到包含「{query}」的内容")
    else:
        print(f"{'─' * 35}")
        print(f"🔍 共找到约 {total_matches} 处匹配")


def index():
    """列出可搜索目录和统计"""
    print("🔎 可搜索目录:\n")

    # rg 可用性
    rg_ok = subprocess.run(["which", "rg"], capture_output=True).returncode == 0
    print(f"   搜索引擎: {'ripgrep (rg) ✅' if rg_ok else 'grep (fallback) ⚠️'}")
    print()

    total_files = 0
    total_size = 0

    for d in SEARCH_DIRS:
        p = Path(d)
        if not p.exists():
            print(f"   ❌ {d} (不存在)")
            continue

        files = list(p.rglob("*"))
        file_count = sum(1 for f in files if f.is_file())
        dir_size = sum(f.stat().st_size for f in files if f.is_file())
        total_files += file_count
        total_size += dir_size

        size_str = f"{dir_size / 1024 / 1024:.1f}MB" if dir_size > 1024*1024 else f"{dir_size / 1024:.1f}KB"
        print(f"   ✅ {d}")
        print(f"      {file_count} 个文件, {size_str}")

    print(f"\n   总计: {total_files} 个文件, {total_size / 1024 / 1024:.1f}MB")


def main():
    parser = argparse.ArgumentParser(description="全文检索")
    sub = parser.add_subparsers(dest="action")

    p_find = sub.add_parser("find", help="搜索")
    p_find.add_argument("--query", required=True, help="搜索关键词")
    p_find.add_argument("--dir", default=None, help="指定搜索目录")
    p_find.add_argument("--type", default=None, help="文件类型 (md/py/txt等)")
    p_find.add_argument("--context", type=int, default=0, help="显示上下文行数")
    p_find.add_argument("--max", type=int, default=30, help="最大结果数")

    sub.add_parser("index", help="目录统计")

    args = parser.parse_args()

    if args.action == "find":
        find(args.query, args.dir, args.type, args.context, args.max)
    elif args.action == "index":
        index()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
