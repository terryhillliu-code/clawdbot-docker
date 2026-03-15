#!/usr/bin/env python3
"""统计文件行数的脚本"""

import sys
from pathlib import Path


def count_lines(file_path: str) -> int:
    """统计单个文件的行数"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    return sum(1 for _ in open(path, encoding='utf-8'))


def main():
    if len(sys.argv) < 2:
        print("用法: python count_lines.py <file> [file2] ...")
        print("示例: python count_lines.py file.txt")
        sys.exit(1)

    total = 0
    for arg in sys.argv[1:]:
        try:
            lines = count_lines(arg)
            print(f"{arg}: {lines} 行")
            total += lines
        except FileNotFoundError as e:
            print(f"❌ {e}")

    if len(sys.argv) > 2:
        print(f"总计: {total} 行")


if __name__ == "__main__":
    main()