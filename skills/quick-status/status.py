#!/usr/bin/env python3
"""系统状态速查"""

import subprocess
import os
import json
import argparse
from datetime import datetime
from pathlib import Path


def get_uptime():
    """容器运行时间"""
    try:
        with open("/proc/uptime") as f:
            seconds = float(f.read().split()[0])
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        mins = int((seconds % 3600) // 60)
        if days > 0:
            return f"{days}天{hours}小时"
        elif hours > 0:
            return f"{hours}小时{mins}分钟"
        else:
            return f"{mins}分钟"
    except:
        return "未知"


def get_memory():
    """内存使用"""
    try:
        with open("/proc/meminfo") as f:
            lines = f.readlines()
        info = {}
        for line in lines:
            parts = line.split()
            info[parts[0].rstrip(":")] = int(parts[1])
        total = info["MemTotal"] // 1024
        avail = info["MemAvailable"] // 1024
        used = total - avail
        pct = round(used / total * 100)
        return f"{used}MB / {total}MB ({pct}%)"
    except:
        return "未知"


def get_disk():
    """磁盘使用"""
    lines = []
    dirs = {
        "下载": "/root/downloads",
        "知识库": "/root/downloads/knowledge-base",
        "归档": "/root/downloads/archives",
        "项目": "/root/downloads/projects",
        "视频": "/root/video_out",
        "工作区": "/root/workspace",
    }
    for name, path in dirs.items():
        if os.path.exists(path):
            try:
                result = subprocess.run(
                    ["du", "-sh", path],
                    capture_output=True, text=True, timeout=5
                )
                size = result.stdout.split()[0] if result.stdout else "0"
                lines.append(f"   {name}: {size}")
            except:
                lines.append(f"   {name}: 未知")

    # 总磁盘
    try:
        st = os.statvfs("/")
        total_gb = (st.f_blocks * st.f_frsize) / (1024**3)
        free_gb = (st.f_bavail * st.f_frsize) / (1024**3)
        used_gb = total_gb - free_gb
        lines.insert(0, f"   总磁盘: {used_gb:.1f}GB / {total_gb:.1f}GB (剩余 {free_gb:.1f}GB)")
    except:
        pass

    return "💾 磁盘\n" + "\n".join(lines)


def get_api():
    """API连通性"""
    lines = []

    # 后端
    try:
        result = subprocess.run(
            ["curl", "-sf", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-time", "5",
             "http://host.docker.internal:8045/v1/models",
             "-H", f"Authorization: Bearer {os.environ.get('OPENAI_API_KEY', '')}"],
            capture_output=True, text=True, timeout=8
        )
        code = result.stdout.strip()
        lines.append(f"   AI后端(8045): {'✅' if code == '200' else '❌ HTTP ' + code}")
    except:
        lines.append("   AI后端(8045): ❌ 超时")

    # GitHub
    try:
        result = subprocess.run(
            ["curl", "-4", "-sf", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-time", "5", "https://api.github.com/"],
            capture_output=True, text=True, timeout=8
        )
        code = result.stdout.strip()
        lines.append(f"   GitHub API: {'✅' if code == '200' else '❌ HTTP ' + code}")
    except:
        lines.append("   GitHub API: ❌ 超时")

    # GH_TOKEN
    gh_token = os.environ.get("GH_TOKEN", "")
    lines.append(f"   GH_TOKEN: {'✅ 已设置' if gh_token else '⚠️ 未设置'}")

    # 天气
    try:
        result = subprocess.run(
            ["curl", "-4", "-sf", "-o", "/dev/null", "-w", "%{http_code}",
             "--max-time", "8", "http://wttr.in/shanghai?format=3"],
            capture_output=True, text=True, timeout=12
        )
        code = result.stdout.strip()
        lines.append(f"   天气源: {'✅' if code == '200' else '❌ HTTP ' + code}")
    except:
        lines.append("   天气源: ❌ 超时")

    return "🔗 API连通\n" + "\n".join(lines)


def get_skills():
    """技能统计"""
    try:
        result = subprocess.run(
            ["openclaw", "skills", "list"],
            capture_output=True, text=True, timeout=10
        )
        output = result.stdout
        ready = output.count("✓ ready")
        missing = output.count("✗ missing")
        return f"🧩 技能: {ready} 可用 / {missing} 缺失"
    except:
        return "🧩 技能: 检查失败"


def get_today_usage():
    """今日请求量（从raw.jsonl估算）"""
    raw_file = "/tmp/raw.jsonl"
    if not os.path.exists(raw_file):
        return "📈 今日请求: 无记录"

    today = datetime.now().strftime("%Y-%m-%d")
    count = 0
    try:
        with open(raw_file) as f:
            for line in f:
                if today in line[:30]:
                    count += 1
        return f"📈 今日请求: ~{count} 条"
    except:
        return "📈 今日请求: 读取失败"


def full_status():
    """完整状态"""
    now = datetime.now()
    print(f"📊 系统状态 — {now.strftime('%Y-%m-%d %H:%M')}")
    print(f"{'─' * 35}")
    print(f"⏱️  运行时间: {get_uptime()}")
    print(f"💾 内存: {get_memory()}")
    print()
    print(get_disk())
    print()
    print(get_api())
    print()
    print(get_skills())
    print(get_today_usage())


def main():
    parser = argparse.ArgumentParser(description="系统状态")
    sub = parser.add_subparsers(dest="action")
    sub.add_parser("all", help="完整状态")
    sub.add_parser("disk", help="磁盘")
    sub.add_parser("api", help="API连通")
    sub.add_parser("skills", help="技能")

    args = parser.parse_args()

    if args.action == "disk":
        print(get_disk())
    elif args.action == "api":
        print(get_api())
    elif args.action == "skills":
        print(get_skills())
    else:
        full_status()


if __name__ == "__main__":
    main()
