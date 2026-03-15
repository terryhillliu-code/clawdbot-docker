"""
Skill Hunter - 搜索并安装 OpenClaw/Agent Skills
用法:
  python3 hunt.py search "关键词"
  python3 hunt.py install <repo_url>
  python3 hunt.py list
"""

import sys
import os
import subprocess
import json
import argparse
import urllib.request
import urllib.parse
from pathlib import Path

SKILLS_DIR = Path("/root/workspace/skills")


def search_github(query, max_results=10):
    """搜索 GitHub 仓库"""
    all_results = {}
    
    search_terms = [
        f"{query} openclaw skill",
        f"{query} mcp server",
    ]
    
    for term in search_terms:
        encoded = urllib.parse.quote(term)
        url = f"https://api.github.com/search/repositories?q={encoded}&sort=stars&order=desc&per_page=15"
        
        try:
            req = urllib.request.Request(url, headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "OpenClaw-SkillHunter/1.0"
            })
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                for item in data.get("items", []):
                    name = item["full_name"]
                    if name not in all_results:
                        desc = (item.get("description") or "").lower()
                        topics = item.get("topics", [])
                        
                        is_skill = any(kw in desc for kw in [
                            "skill", "mcp", "agent", "openclaw", "cline", "claude", "tool"
                        ]) or any(t in topics for t in [
                            "skill", "mcp", "agent", "openclaw", "cline"
                        ])
                        
                        all_results[name] = {
                            "name": item["name"],
                            "full_name": name,
                            "stars": item["stargazers_count"],
                            "url": item["html_url"],
                            "desc": item.get("description", ""),
                            "topics": topics,
                            "is_skill": is_skill,
                            "updated": item.get("updated_at", "")[:10],
                        }
        except Exception as e:
            print(f"  [warn] {e}")
    
    results = sorted(
        all_results.values(),
        key=lambda x: (x["is_skill"], x["stars"]),
        reverse=True
    )
    return results[:max_results]


def search_command(query, max_results=10):
    """搜索 skill"""
    print(f"\n🔍 搜索: '{query}'\n")
    
    results = search_github(query, max_results)
    
    if not results:
        print("📭 未找到相关仓库")
        return
    
    skill_repos = [r for r in results if r["is_skill"]]
    other_repos = [r for r in results if not r["is_skill"]]
    
    if skill_repos:
        print("🎯 相关 Skill 仓库：\n")
        for i, r in enumerate(skill_repos, 1):
            topics_str = f" [{', '.join(r['topics'][:3])}]" if r['topics'] else ""
            print(f"  {i}. {r['full_name']} ⭐{r['stars']}{topics_str}")
            if r['desc']:
                desc = r['desc'][:80] + "..." if len(r['desc']) > 80 else r['desc']
                print(f"     {desc}")
            print(f"     🔗 {r['url']}")
            print()
    
    if other_repos and len(skill_repos) < 5:
        print("📦 其他相关仓库：\n")
        for r in other_repos[:5]:
            print(f"  • {r['full_name']} ⭐{r['stars']}")
            print(f"    {r['url']}")
            print()
    
    print("=" * 50)
    print("💡 安装: python3 hunt.py install <仓库URL>")


def install_command(repo_url):
    """安装 skill"""
    if "github.com" in repo_url:
        parts = repo_url.rstrip("/").split("/")
        repo_name = parts[-1].replace(".git", "")
    else:
        repo_name = repo_url.split("/")[-1]
    
    target_dir = SKILLS_DIR / repo_name
    
    if target_dir.exists():
        print(f"⚠️  目录已存在: {target_dir}")
        return False
    
    print(f"\n📦 安装: {repo_name}")
    print(f"   目标: {target_dir}\n")
    
    try:
        result = subprocess.run(
            ["git", "clone", "--depth=1", repo_url, str(target_dir)],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print(f"✅ 安装成功！")
            
            if (target_dir / "SKILL.md").exists() or (target_dir / "skill.md").exists():
                print(f"   ✓ 找到 SKILL.md")
            else:
                print(f"   ⚠️ 未找到 SKILL.md")
            
            if (target_dir / "requirements.txt").exists():
                print(f"   📋 安装依赖...")
                subprocess.run(["pip3", "install", "-r", str(target_dir / "requirements.txt"), "-q"], timeout=120)
            
            print(f"\n   重启后生效: docker restart clawdbot")
            return True
        else:
            print(f"❌ 失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 出错: {e}")
        return False


def list_command():
    """列出已安装"""
    print(f"\n📂 已安装 Skills:\n")
    
    for d in sorted(SKILLS_DIR.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        
        if (d / "SKILL.md").exists() or (d / "skill.md").exists():
            status = "✅"
        elif (d / "SKILL.md.disabled").exists():
            status = "⏸️ "
        else:
            status = "⚠️ "
        
        scripts = len(list(d.glob("scripts/*.py"))) + len(list(d.glob("scripts/*.sh")))
        info = f"({scripts} scripts)" if scripts else ""
        print(f"  {status} {d.name} {info}")


def main():
    parser = argparse.ArgumentParser(description="Skill Hunter")
    subparsers = parser.add_subparsers(dest="command")
    
    sp = subparsers.add_parser("search", help="搜索 skill")
    sp.add_argument("query", help="关键词")
    sp.add_argument("-n", type=int, default=10, help="结果数")
    
    ip = subparsers.add_parser("install", help="安装 skill")
    ip.add_argument("url", help="GitHub URL")
    
    subparsers.add_parser("list", help="列出已安装")
    
    args = parser.parse_args()
    
    if args.command == "search":
        search_command(args.query, args.n)
    elif args.command == "install":
        install_command(args.url)
    elif args.command == "list":
        list_command()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
