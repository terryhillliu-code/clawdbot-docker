#!/usr/bin/env python3
"""架构图生成（Mermaid）"""

import argparse
import re
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = Path("/root/downloads/diagrams")


def save_diagram(title, code):
    """保存 Mermaid 图"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    safe_title = re.sub(r'[^\w\u4e00-\u9fff-]', '_', title)[:50]
    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"{date_str}_{safe_title}.md"
    filepath = OUTPUT_DIR / filename

    content = f"""# {title}

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

```mermaid
{code.strip()}
可在 GitHub、Typora、VS Code (Markdown Preview Mermaid) 中查看渲染效果。
filepath.write_text(content, encoding="utf-8")
print(f"✅ 架构图已保存: {filepath}")
print(f"   标题: {title}")
print(f"   💡 用支持 Mermaid 的工具打开即可看到图形")
def list_diagrams():
"""列出已保存的图"""
if not OUTPUT_DIR.exists():
print("📭 暂无保存的图")
return
files = sorted(OUTPUT_DIR.glob("*.md"), reverse=True)
if not files:
    print("📭 暂无保存的图")
    return

print(f"📐 已保存 {len(files)} 张图:\n")
for i, f in enumerate(files[:20], 1):
    print(f"  {i}. {f.name}")
def main():
parser = argparse.ArgumentParser(description="架构图生成")
sub = parser.add_subparsers(dest="action")
p_save = sub.add_parser("save", help="保存图")
p_save.add_argument("--title", required=True)
p_save.add_argument("--code", required=True, help="Mermaid 代码")

sub.add_parser("list", help="列出已保存的图")

args = parser.parse_args()

if args.action == "save":
    save_diagram(args.title, args.code)
elif args.action == "list":
    list_diagrams()
else:
    parser.print_help()
if name == "main":
main()
