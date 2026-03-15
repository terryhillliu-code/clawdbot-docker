#!/usr/bin/env python3
"""项目笔记管理工具"""

import json
import argparse
from datetime import datetime
from pathlib import Path

PROJECTS_DIR = Path("/root/downloads/projects")


def create_project(name):
    """创建新项目"""
    safe_name = name.replace(" ", "-").replace("/", "-")
    project_dir = PROJECTS_DIR / safe_name
    project_dir.mkdir(parents=True, exist_ok=True)

    meta_path = project_dir / "meta.json"
    if meta_path.exists():
        print(f"📁 项目「{name}」已存在")
        return

    meta = {
        "name": name,
        "created": datetime.now().isoformat(),
        "updated": datetime.now().isoformat(),
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    # 初始化三个文件
    for fname in ["notes.md", "decisions.md", "todo.md"]:
        filepath = project_dir / fname
        if not filepath.exists():
            title = {"notes.md": "笔记", "decisions.md": "决策记录", "todo.md": "待办事项"}[fname]
            filepath.write_text(f"# {name} - {title}\n\n", encoding="utf-8")

    print(f"✅ 项目「{name}」已创建: {project_dir}")


def add_entry(project, entry_type, content):
    """添加条目"""
    project_dir = find_project(project)
    if not project_dir:
        print(f"❌ 项目「{project}」不存在，先创建它")
        create_project(project)
        project_dir = find_project(project)

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    if entry_type == "note":
        filepath = project_dir / "notes.md"
        entry = f"\n## {now}\n\n{content}\n"
    elif entry_type == "decision":
        filepath = project_dir / "decisions.md"
        entry = f"\n## [{now}] 决策\n\n{content}\n"
    elif entry_type == "todo":
        filepath = project_dir / "todo.md"
        entry = f"\n- [ ] {content}  _(添加于 {now})_\n"
    else:
        print(f"❌ 未知类型: {entry_type}，可选: note, decision, todo")
        return

    with open(filepath, "a", encoding="utf-8") as f:
        f.write(entry)

    # 更新时间
    update_meta(project_dir)

    type_name = {"note": "笔记", "decision": "决策", "todo": "待办"}[entry_type]
    print(f"✅ 已添加{type_name}到「{project}」")


def done_todo(project, index):
    """完成待办"""
    project_dir = find_project(project)
    if not project_dir:
        print(f"❌ 项目「{project}」不存在")
        return

    filepath = project_dir / "todo.md"
    if not filepath.exists():
        print("❌ 没有待办文件")
        return

    lines = filepath.read_text(encoding="utf-8").splitlines()
    todo_count = 0
    target_line = -1

    for i, line in enumerate(lines):
        if "- [ ]" in line:
            todo_count += 1
            if todo_count == index:
                target_line = i
                break

    if target_line == -1:
        print(f"❌ 未找到第 {index} 条待办")
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines[target_line] = lines[target_line].replace("- [ ]", f"- [x]") + f"  ✅ _{now}_"
    filepath.write_text("\n".join(lines) + "\n", encoding="utf-8")
    update_meta(project_dir)
    print(f"✅ 已完成第 {index} 条待办")


def show_project(project):
    """查看项目详情"""
    project_dir = find_project(project)
    if not project_dir:
        print(f"❌ 项目「{project}」不存在")
        return

    meta_path = project_dir / "meta.json"
    if meta_path.exists():
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        print(f"📁 项目: {meta['name']}")
        print(f"   创建: {meta['created'][:10]}")
        print(f"   更新: {meta['updated'][:10]}")
    print()

    for fname, emoji, title in [
        ("todo.md", "☑️", "待办事项"),
        ("notes.md", "📝", "笔记"),
        ("decisions.md", "⚖️", "决策记录"),
    ]:
        filepath = project_dir / fname
        if filepath.exists():
            content = filepath.read_text(encoding="utf-8").strip()
            lines = content.splitlines()
            # 跳过标题行
            body_lines = [l for l in lines[1:] if l.strip()]
            if body_lines:
                print(f"{emoji} {title}:")
                for line in body_lines:
                    print(f"   {line}")
                print()


def list_projects():
    """列出所有项目"""
    if not PROJECTS_DIR.exists():
        print("📭 暂无项目")
        return

    projects = []
    for d in sorted(PROJECTS_DIR.iterdir()):
        if d.is_dir():
            meta_path = d / "meta.json"
            if meta_path.exists():
                with open(meta_path, encoding="utf-8") as f:
                    meta = json.load(f)
                projects.append(meta)
            else:
                projects.append({"name": d.name, "created": "?", "updated": "?"})

    if not projects:
        print("📭 暂无项目")
        return

    print(f"📁 共 {len(projects)} 个项目:\n")
    for i, p in enumerate(projects, 1):
        created = p.get("created", "?")[:10]
        updated = p.get("updated", "?")[:10]
        print(f"  {i}. {p['name']}")
        print(f"     创建: {created}  更新: {updated}")
        print()


def find_project(name):
    """查找项目目录"""
    if not PROJECTS_DIR.exists():
        return None
    safe_name = name.replace(" ", "-").replace("/", "-")

    # 精确匹配
    exact = PROJECTS_DIR / safe_name
    if exact.exists():
        return exact

    # 模糊匹配
    for d in PROJECTS_DIR.iterdir():
        if d.is_dir() and name.lower() in d.name.lower():
            return d

    return None


def update_meta(project_dir):
    """更新项目修改时间"""
    meta_path = project_dir / "meta.json"
    if meta_path.exists():
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        meta["updated"] = datetime.now().isoformat()
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="项目笔记工具")
    sub = parser.add_subparsers(dest="command")

    p_create = sub.add_parser("create", help="创建项目")
    p_create.add_argument("--name", required=True, help="项目名")

    p_add = sub.add_parser("add", help="添加条目")
    p_add.add_argument("--project", required=True, help="项目名")
    p_add.add_argument("--type", required=True, choices=["note", "decision", "todo"], help="类型")
    p_add.add_argument("--content", required=True, help="内容")

    p_done = sub.add_parser("done", help="完成待办")
    p_done.add_argument("--project", required=True, help="项目名")
    p_done.add_argument("--index", required=True, type=int, help="待办序号")

    p_show = sub.add_parser("show", help="查看项目")
    p_show.add_argument("--project", required=True, help="项目名")

    sub.add_parser("list", help="列出所有项目")

    args = parser.parse_args()

    if args.command == "create":
        create_project(args.name)
    elif args.command == "add":
        add_entry(args.project, args.type, args.content)
    elif args.command == "done":
        done_todo(args.project, args.index)
    elif args.command == "show":
        show_project(args.project)
    elif args.command == "list":
        list_projects()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
