#!/usr/bin/env python3
"""项目管理工具"""
import argparse
import subprocess
import json
import os
import sys
from pathlib import Path
from datetime import datetime

def run(cmd, cwd=None, check=True):
    """执行命令并返回输出"""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd, timeout=30)
        if check and r.returncode != 0:
            return None, r.stderr.strip()
        return r.stdout.strip(), None
    except subprocess.TimeoutExpired:
        return None, "命令超时"
    except Exception as e:
        return None, str(e)

def cmd_status(args):
    """项目状态总览"""
    path = args.path
    if not Path(path, ".git").exists():
        print(f"⚠️  {path} 不是 git 仓库")
        return

    # 分支
    branch, _ = run("git branch --show-current", cwd=path)
    # 远程
    remote, _ = run("git remote -v", cwd=path)
    # 状态
    status, _ = run("git status --short", cwd=path)
    # 最近提交
    log, _ = run("git log --oneline -5", cwd=path)
    # 未推送
    unpushed, _ = run("git log --oneline @{u}..HEAD 2>/dev/null", cwd=path)

    print(f"📁 项目: {Path(path).name}")
    print(f"🌿 分支: {branch or '未知'}")
    print()

    if remote:
        print("🔗 远程仓库:")
        for line in remote.split("\n")[:2]:
            print(f"   {line}")
        print()

    if status:
        changed = len(status.split("\n"))
        print(f"📝 未提交变更: {changed} 个文件")
        for line in status.split("\n")[:10]:
            print(f"   {line}")
        if changed > 10:
            print(f"   ... 还有 {changed-10} 个")
        print()
    else:
        print("✅ 工作区干净")
        print()

    if unpushed:
        count = len(unpushed.split("\n"))
        print(f"⬆️  未推送提交: {count} 个")
        print()

    if log:
        print("📋 最近提交:")
        for line in log.split("\n"):
            print(f"   {line}")

def cmd_init(args):
    """初始化新项目"""
    project_path = Path(args.path) / args.name
    project_path.mkdir(parents=True, exist_ok=True)

    run("git init", cwd=str(project_path))

    # 创建基础文件
    readme = f"# {args.name}\n\n创建于 {datetime.now().strftime('%Y-%m-%d')}\n"
    (project_path / "README.md").write_text(readme)

    gitignore = "__pycache__/\n*.py[cod]\nnode_modules/\n.env\n.DS_Store\n"
    (project_path / ".gitignore").write_text(gitignore)

    run("git add -A && git commit -m 'init: 项目初始化'", cwd=str(project_path))

    print(f"✅ 项目已创建: {project_path}")
    print(f"   README.md + .gitignore")

def cmd_commit(args):
    """快速提交"""
    path = args.path
    status, _ = run("git status --short", cwd=path)
    if not status:
        print("✅ 没有需要提交的变更")
        return

    changed = len(status.split("\n"))
    run("git add -A", cwd=path)

    msg = args.message or f"update: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    out, err = run(f'git commit -m "{msg}"', cwd=path)

    if err:
        print(f"❌ 提交失败: {err}")
    else:
        print(f"✅ 已提交 {changed} 个文件")
        print(f"   消息: {msg}")

def cmd_branch(args):
    """分支管理"""
    path = args.path
    if args.name:
        out, err = run(f"git checkout -b {args.name}", cwd=path)
        if err and "already exists" in err:
            run(f"git checkout {args.name}", cwd=path)
            print(f"🌿 切换到分支: {args.name}")
        elif err:
            print(f"❌ {err}")
        else:
            print(f"✅ 创建并切换到分支: {args.name}")
    else:
        out, _ = run("git branch -a", cwd=path)
        print("🌿 分支列表:")
        for line in (out or "").split("\n"):
            print(f"   {line}")

def cmd_log(args):
    """提交历史"""
    fmt = "--pretty=format:%h %ad %s (%an)" if not args.graph else "--pretty=format:%h %ad %s (%an) --graph"
    out, _ = run(f"git log --oneline -n {args.count} --date=short {fmt}", cwd=args.path)
    if out:
        print("📋 提交历史:")
        for line in out.split("\n"):
            print(f"   {line}")
    else:
        print("📋 无提交记录")

def cmd_stats(args):
    """代码统计"""
    path = args.path

    # 文件类型统计
    out, _ = run("git ls-files", cwd=path)
    if not out:
        print("⚠️  无文件")
        return

    files = out.split("\n")
    ext_count = {}
    for f in files:
        ext = Path(f).suffix or "(无后缀)"
        ext_count[ext] = ext_count.get(ext, 0) + 1

    # 代码行数
    total_lines = 0
    for f in files:
        fp = Path(path) / f
        if fp.exists() and fp.is_file():
            try:
                total_lines += len(fp.read_text(errors="ignore").split("\n"))
            except:
                pass

    # 贡献者
    authors, _ = run("git shortlog -sn --no-merges", cwd=path)

    # 提交数
    commit_count, _ = run("git rev-list --count HEAD", cwd=path)

    print(f"📊 项目统计: {Path(path).name}")
    print(f"   文件数: {len(files)}")
    print(f"   代码行数: {total_lines:,}")
    print(f"   提交次数: {commit_count or 0}")
    print()
    print("   文件类型:")
    for ext, count in sorted(ext_count.items(), key=lambda x: -x[1])[:10]:
        print(f"     {ext:12s} {count:4d} 个")

    if authors:
        print()
        print("   贡献者:")
        for line in authors.split("\n")[:5]:
            print(f"     {line.strip()}")

def cmd_issues(args):
    """列出 Issue"""
    out, err = run(f"gh issue list --repo {args.repo} --limit 20 --json number,title,state,author,labels,createdAt")
    if err:
        print(f"❌ {err}")
        return

    issues = json.loads(out or "[]")
    if not issues:
        print("📋 没有 Issue")
        return

    print(f"📋 Issue 列表 ({args.repo}):")
    for i in issues:
        state = "🟢" if i["state"] == "OPEN" else "🟣"
        labels = " ".join(f"[{l['name']}]" for l in i.get("labels", []))
        print(f"  {state} #{i['number']:4d} {i['title'][:50]:50s} {labels}")

def cmd_issue_create(args):
    """创建 Issue"""
    cmd = f'gh issue create --repo {args.repo} --title "{args.title}"'
    if args.body:
        cmd += f' --body "{args.body}"'
    if args.label:
        cmd += f' --label "{args.label}"'
    out, err = run(cmd)
    if err:
        print(f"❌ {err}")
    else:
        print(f"✅ Issue 已创建: {out}")

def cmd_issue_close(args):
    """关闭 Issue"""
    out, err = run(f"gh issue close {args.number} --repo {args.repo}")
    print(f"✅ Issue #{args.number} 已关闭" if not err else f"❌ {err}")

def cmd_prs(args):
    """列出 PR"""
    out, err = run(f"gh pr list --repo {args.repo} --limit 20 --json number,title,state,author,headRefName,createdAt")
    if err:
        print(f"❌ {err}")
        return

    prs = json.loads(out or "[]")
    if not prs:
        print("📋 没有 PR")
        return

    print(f"📋 PR 列表 ({args.repo}):")
    for p in prs:
        state = "🟢" if p["state"] == "OPEN" else "🟣"
        print(f"  {state} #{p['number']:4d} {p['title'][:45]:45s} ← {p['headRefName']}")

def cmd_pr_create(args):
    """创建 PR"""
    cmd = f'gh pr create --repo {args.repo} --title "{args.title}" --head {args.head}'
    if args.body:
        cmd += f' --body "{args.body}"'
    if args.base:
        cmd += f' --base {args.base}'
    out, err = run(cmd)
    if err:
        print(f"❌ {err}")
    else:
        print(f"✅ PR 已创建: {out}")

def cmd_pr_view(args):
    """查看 PR"""
    out, err = run(f"gh pr view {args.number} --repo {args.repo} --json title,state,body,author,headRefName,baseRefName,additions,deletions,changedFiles,reviews,statusCheckRollup")
    if err:
        print(f"❌ {err}")
        return
    pr = json.loads(out)
    print(f"📋 PR #{args.number}: {pr['title']}")
    print(f"   状态: {pr['state']}")
    print(f"   分支: {pr['headRefName']} → {pr['baseRefName']}")
    print(f"   变更: +{pr['additions']} -{pr['deletions']} ({pr['changedFiles']} 文件)")
    if pr.get("body"):
        print(f"   描述: {pr['body'][:100]}")

def cmd_search(args):
    """搜索仓库"""
    out, err = run(f'gh search repos "{args.query}" --limit 10 --json fullName,description,stargazersCount,language')
    if err:
        print(f"❌ {err}")
        return
    repos = json.loads(out or "[]")
    print(f"🔍 搜索: {args.query}")
    for r in repos:
        stars = r.get("stargazersCount", 0)
        lang = r.get("language", "-")
        desc = (r.get("description") or "")[:40]
        print(f"  ⭐{stars:>6} {r['fullName']:35s} [{lang}] {desc}")

def main():
    parser = argparse.ArgumentParser(description="项目管理工具")
    sub = parser.add_subparsers(dest="command")

    # status
    p = sub.add_parser("status")
    p.add_argument("--path", default="/root/workspace")

    # init
    p = sub.add_parser("init")
    p.add_argument("--name", required=True)
    p.add_argument("--path", default="/root/workspace")

    # commit
    p = sub.add_parser("commit")
    p.add_argument("--path", default="/root/workspace")
    p.add_argument("--message", "-m", default="")

    # branch
    p = sub.add_parser("branch")
    p.add_argument("--path", default="/root/workspace")
    p.add_argument("--name", default="")

    # log
    p = sub.add_parser("log")
    p.add_argument("--path", default="/root/workspace")
    p.add_argument("--count", "-n", type=int, default=10)
    p.add_argument("--graph", action="store_true")

    # stats
    p = sub.add_parser("stats")
    p.add_argument("--path", default="/root/workspace")

    # issues
    p = sub.add_parser("issues")
    p.add_argument("--repo", required=True)

    # issue-create
    p = sub.add_parser("issue-create")
    p.add_argument("--repo", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--body", default="")
    p.add_argument("--label", default="")

    # issue-close
    p = sub.add_parser("issue-close")
    p.add_argument("--repo", required=True)
    p.add_argument("--number", type=int, required=True)

    # prs
    p = sub.add_parser("prs")
    p.add_argument("--repo", required=True)

    # pr-create
    p = sub.add_parser("pr-create")
    p.add_argument("--repo", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--body", default="")
    p.add_argument("--head", required=True)
    p.add_argument("--base", default="main")

    # pr-view
    p = sub.add_parser("pr-view")
    p.add_argument("--repo", required=True)
    p.add_argument("--number", type=int, required=True)

    # search
    p = sub.add_parser("search")
    p.add_argument("--query", "-q", required=True)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    cmds = {
        "status": cmd_status, "init": cmd_init, "commit": cmd_commit,
        "branch": cmd_branch, "log": cmd_log, "stats": cmd_stats,
        "issues": cmd_issues, "issue-create": cmd_issue_create,
        "issue-close": cmd_issue_close, "prs": cmd_prs,
        "pr-create": cmd_pr_create, "pr-view": cmd_pr_view,
        "search": cmd_search,
    }
    cmds[args.command](args)

if __name__ == "__main__":
    main()
