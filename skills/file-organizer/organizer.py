#!/usr/bin/env python3
"""文件整理/下载目录管家"""

import os
import hashlib
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

DOWNLOADS = Path("/root/downloads")

# 文件分类规则
CATEGORIES = {
    "documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".epub", ".csv", ".xlsx", ".xls", ".pptx"},
    "images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".ico", ".tiff"},
    "videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"},
    "audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"},
    "archives": {".zip", ".tar", ".gz", ".bz2", ".7z", ".rar", ".xz", ".tgz"},
    "code": {".py", ".js", ".ts", ".sh", ".bash", ".json", ".yaml", ".yml", ".toml", ".html", ".css", ".sql"},
}

# 临时文件模式
TEMP_PATTERNS = {".tmp", ".temp", ".log", ".bak", ".swp", ".swo", ".DS_Store", "Thumbs.db"}
TEMP_DIRS = {"__pycache__", ".cache", "node_modules", ".tmp"}


def get_category(suffix):
    """根据后缀获取分类"""
    suffix = suffix.lower()
    for cat, exts in CATEGORIES.items():
        if suffix in exts:
            return cat
    return None


def human_size(size_bytes):
    """人类可读大小"""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f}TB"


def stats():
    """目录统计"""
    if not DOWNLOADS.exists():
        print("📭 下载目录不存在")
        return

    type_stats = defaultdict(lambda: {"count": 0, "size": 0})
    total_files = 0
    total_size = 0

    for f in DOWNLOADS.rglob("*"):
        if f.is_file():
            total_files += 1
            size = f.stat().st_size
            total_size += size
            cat = get_category(f.suffix) or "other"
            type_stats[cat]["count"] += 1
            type_stats[cat]["size"] += size

    print(f"📊 下载目录统计: {DOWNLOADS}")
    print(f"   总文件: {total_files}")
    print(f"   总大小: {human_size(total_size)}")
    print()

    if type_stats:
        print("   按类型:")
        for cat in sorted(type_stats, key=lambda c: type_stats[c]["size"], reverse=True):
            s = type_stats[cat]
            print(f"   {cat:12s}: {s['count']:4d} 个, {human_size(s['size'])}")


def organize(dry_run=True):
    """按类型整理文件"""
    if not DOWNLOADS.exists():
        print("📭 下载目录不存在")
        return

    moves = []
    # 只整理根目录下的散落文件，不动已分类子目录
    for f in DOWNLOADS.iterdir():
        if f.is_file() and not f.name.startswith("."):
            cat = get_category(f.suffix)
            if cat:
                target_dir = DOWNLOADS / cat
                target = target_dir / f.name
                if not target.exists():
                    moves.append((f, target_dir, target))

    if not moves:
        print("✅ 下载目录已经很整洁，无需整理")
        return

    action = "预览" if dry_run else "执行"
    print(f"🗂️ 文件整理（{action}）：共 {len(moves)} 个文件\n")

    for src, target_dir, target in moves:
        print(f"   {src.name} → {target_dir.name}/")
        if not dry_run:
            target_dir.mkdir(exist_ok=True)
            src.rename(target)

    if dry_run:
        print(f"\n💡 确认无误后执行: organize（不带 --dry-run）")
    else:
        print(f"\n✅ 已整理 {len(moves)} 个文件")


def clean(dry_run=True):
    """清理临时文件"""
    if not DOWNLOADS.exists():
        print("📭 下载目录不存在")
        return

    to_delete = []
    freed = 0

    for f in DOWNLOADS.rglob("*"):
        if f.is_file():
            if f.suffix.lower() in TEMP_PATTERNS or f.name in TEMP_PATTERNS:
                size = f.stat().st_size
                to_delete.append((f, size))
                freed += size
        elif f.is_dir() and f.name in TEMP_DIRS:
            try:
                dir_size = sum(ff.stat().st_size for ff in f.rglob("*") if ff.is_file())
                to_delete.append((f, dir_size))
                freed += dir_size
            except:
                pass

    if not to_delete:
        print("✅ 没有找到临时文件")
        return

    action = "预览" if dry_run else "执行"
    print(f"🧹 清理临时文件（{action}）：共 {len(to_delete)} 项，可释放 {human_size(freed)}\n")

    for item, size in to_delete:
        tag = "📁" if item.is_dir() else "📄"
        print(f"   {tag} {item.relative_to(DOWNLOADS)} ({human_size(size)})")
        if not dry_run:
            if item.is_dir():
                import shutil
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)

    if dry_run:
        print(f"\n💡 确认无误后执行: clean（不带 --dry-run）")
    else:
        print(f"\n✅ 已清理，释放 {human_size(freed)}")


def find_big(top=10):
    """查找大文件"""
    if not DOWNLOADS.exists():
        print("📭 下载目录不存在")
        return

    files = []
    for f in DOWNLOADS.rglob("*"):
        if f.is_file():
            files.append((f, f.stat().st_size))

    files.sort(key=lambda x: x[1], reverse=True)
    show = files[:top]

    if not show:
        print("📭 没有文件")
        return

    print(f"📦 最大的 {len(show)} 个文件:\n")
    for i, (f, size) in enumerate(show, 1):
        rel = f.relative_to(DOWNLOADS) if str(f).startswith(str(DOWNLOADS)) else f
        print(f"   {i:2d}. {human_size(size):>8s}  {rel}")


def find_duplicates():
    """查找重复文件（按大小+部分hash）"""
    if not DOWNLOADS.exists():
        print("📭 下载目录不存在")
        return

    # 按大小分组
    size_groups = defaultdict(list)
    for f in DOWNLOADS.rglob("*"):
        if f.is_file() and f.stat().st_size > 0:
            size_groups[f.stat().st_size].append(f)

    # 只检查大小相同的
    duplicates = []
    for size, files in size_groups.items():
        if len(files) < 2:
            continue
        # 用前4KB hash区分
        hash_groups = defaultdict(list)
        for f in files:
            try:
                with open(f, "rb") as fp:
                    h = hashlib.md5(fp.read(4096)).hexdigest()
                hash_groups[h].append(f)
            except:
                pass
        for h, group in hash_groups.items():
            if len(group) >= 2:
                duplicates.append((size, group))

    if not duplicates:
        print("✅ 没有发现重复文件")
        return

    total_waste = 0
    print(f"🔍 发现 {len(duplicates)} 组重复文件:\n")
    for i, (size, group) in enumerate(duplicates, 1):
        waste = size * (len(group) - 1)
        total_waste += waste
        print(f"   组{i} ({human_size(size)} × {len(group)} 份):")
        for f in group:
            rel = f.relative_to(DOWNLOADS) if str(f).startswith(str(DOWNLOADS)) else f
            print(f"      {rel}")
        print()

    print(f"   💡 重复文件浪费空间: {human_size(total_waste)}")


def main():
    parser = argparse.ArgumentParser(description="文件整理管家")
    sub = parser.add_subparsers(dest="action")

    sub.add_parser("stats", help="目录统计")

    p_org = sub.add_parser("organize", help="按类型整理")
    p_org.add_argument("--dry-run", action="store_true", help="仅预览")

    p_clean = sub.add_parser("clean", help="清理临时文件")
    p_clean.add_argument("--dry-run", action="store_true", help="仅预览")

    p_big = sub.add_parser("big", help="查找大文件")
    p_big.add_argument("--top", type=int, default=10, help="显示前N个")

    sub.add_parser("duplicates", help="查找重复文件")

    args = parser.parse_args()

    if args.action == "stats":
        stats()
    elif args.action == "organize":
        organize(args.dry_run)
    elif args.action == "clean":
        clean(args.dry_run)
    elif args.action == "big":
        find_big(args.top)
    elif args.action == "duplicates":
        find_duplicates()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
