#!/usr/bin/env python3
"""硬件规格对比工具"""

import argparse
import json
import re
import yaml
from datetime import datetime
from pathlib import Path
from collections import OrderedDict

LIBRARY_DIR = Path("/root/downloads/spec-library")
OUTPUT_DIR = Path("/root/downloads/documents")


def load_yaml(filepath):
    """加载YAML"""
    with open(filepath, encoding="utf-8") as f:
        return yaml.safe_load(f)


def compare(data_file):
    """生成对比表"""
    data = load_yaml(data_file)
    category = data.get("category", "硬件")
    items = data.get("items", [])

    if len(items) < 2:
        print("❌ 至少需要 2 个对比项")
        return

    # 收集所有规格字段
    all_keys = OrderedDict()
    for item in items:
        for key in item.get("specs", {}):
            all_keys[key] = True

    names = [item["name"] for item in items]

    # 生成 Markdown 对比表
    lines = []
    lines.append(f"# {category} 规格对比\n")
    lines.append(f"日期: {datetime.now().strftime('%Y-%m-%d')}\n")

    # 表头
    header = "| 参数 | " + " | ".join(names) + " |"
    sep = "|------|" + "|".join(["------"] * len(names)) + "|"
    lines.append(header)
    lines.append(sep)

    # 数据行 + 差异标记
    for key in all_keys:
        values = []
        for item in items:
            v = item.get("specs", {}).get(key, "-")
            values.append(str(v))

        # 差异高亮：如果值不同，标粗最优的
        highlighted = highlight_best(key, values)
        row = f"| {key} | " + " | ".join(highlighted) + " |"
        lines.append(row)

    # 输出
    result = "\n".join(lines)
    print(result)

    # 保存文件
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_names = "_vs_".join(n.replace(" ", "_")[:20] for n in names[:3])
    filename = f"{datetime.now().strftime('%Y%m%d')}_对比_{safe_names}.md"
    filepath = OUTPUT_DIR / filename
    filepath.write_text(result, encoding="utf-8")
    print(f"\n💾 已保存: {filepath}")


def highlight_best(key, values):
    """尝试高亮最优值"""
    # 数值越大越好的字段
    bigger_better = {"核心数", "线程数", "频率", "最大频率", "基础频率",
                     "缓存", "L3缓存", "L2缓存", "内存通道", "带宽",
                     "TOPS", "TFLOPS", "容量", "速率", "线程"}
    # 数值越小越好的字段
    smaller_better = {"TDP", "功耗", "价格", "延迟", "制程"}

    # 提取数值
    nums = []
    for v in values:
        n = extract_number(v)
        nums.append(n)

    if all(n is not None for n in nums) and len(set(nums)) > 1:
        key_lower = key.lower()
        is_bigger = any(k in key for k in bigger_better)
        is_smaller = any(k in key for k in smaller_better)

        if is_bigger:
            best_idx = nums.index(max(nums))
            return [f"**{v}** ✓" if i == best_idx else v for i, v in enumerate(values)]
        elif is_smaller:
            best_idx = nums.index(min(nums))
            return [f"**{v}** ✓" if i == best_idx else v for i, v in enumerate(values)]

    return values


def extract_number(s):
    """从字符串提取数值"""
    s = str(s).replace(",", "").replace("$", "").replace("¥", "")
    match = re.search(r'[\d.]+', s)
    if match:
        try:
            return float(match.group())
        except:
            pass
    return None


def save_to_library(data_file):
    """保存规格到库"""
    data = load_yaml(data_file)
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)

    category = data.get("category", "unknown")
    for item in data.get("items", []):
        name = item.get("name", "unnamed")
        safe_name = re.sub(r'[^\w\u4e00-\u9fff-]', '_', name)
        filepath = LIBRARY_DIR / f"{safe_name}.yaml"

        entry = {
            "name": name,
            "category": category,
            "specs": item.get("specs", {}),
            "saved": datetime.now().isoformat(),
        }

        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(entry, f, allow_unicode=True, default_flow_style=False)
        print(f"✅ 已保存: {name} → {filepath}")


def list_library():
    """列出规格库"""
    if not LIBRARY_DIR.exists():
        print("📭 规格库为空")
        return

    files = sorted(LIBRARY_DIR.glob("*.yaml"))
    if not files:
        print("📭 规格库为空")
        return

    print(f"⚖️ 规格库（{len(files)} 条）:\n")
    categories = {}
    for f in files:
        with open(f, encoding="utf-8") as fp:
            data = yaml.safe_load(fp)
        cat = data.get("category", "未分类")
        categories.setdefault(cat, []).append(data.get("name", f.stem))

    for cat, names in categories.items():
        print(f"  [{cat}]")
        for name in names:
            print(f"    · {name}")
        print()


def compare_saved(names_str):
    """从规格库对比"""
    names = [n.strip() for n in names_str.split(",")]
    if len(names) < 2:
        print("❌ 至少提供 2 个名称，逗号分隔")
        return

    items = []
    category = ""
    for name in names:
        safe = re.sub(r'[^\w\u4e00-\u9fff-]', '_', name)
        filepath = LIBRARY_DIR / f"{safe}.yaml"
        if not filepath.exists():
            # 模糊搜索
            found = None
            for f in LIBRARY_DIR.glob("*.yaml"):
                if name.lower() in f.stem.lower():
                    found = f
                    break
            if not found:
                print(f"❌ 规格库中未找到: {name}")
                return
            filepath = found

        with open(filepath, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        items.append(data)
        category = data.get("category", category)

    # 构造对比数据
    import tempfile
    compare_data = {"category": category, "items": items}
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False)
    yaml.dump(compare_data, tmp, allow_unicode=True)
    tmp.close()

    compare(tmp.name)
    os.unlink(tmp.name)


def main():
    parser = argparse.ArgumentParser(description="硬件规格对比")
    sub = parser.add_subparsers(dest="action")

    p_cmp = sub.add_parser("compare", help="对比（YAML输入）")
    p_cmp.add_argument("--data", required=True)

    p_save = sub.add_parser("save", help="保存到规格库")
    p_save.add_argument("--data", required=True)

    sub.add_parser("library", help="查看规格库")

    p_cs = sub.add_parser("compare-saved", help="从规格库对比")
    p_cs.add_argument("--names", required=True, help="名称，逗号分隔")

    args = parser.parse_args()

    if args.action == "compare":
        compare(args.data)
    elif args.action == "save":
        save_to_library(args.data)
    elif args.action == "library":
        list_library()
    elif args.action == "compare-saved":
        compare_saved(args.names)
    else:
        parser.print_help()


if __name__ == "__main__":
    import os
    main()
