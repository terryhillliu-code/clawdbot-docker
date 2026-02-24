#!/usr/bin/env python3
"""运维工具"""
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

def run(cmd):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        return r.stdout.strip(), r.stderr.strip(), r.returncode
    except Exception as e:
        return "", str(e), 1

def cmd_docker_ps(args):
    out, err, _ = run("docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'")
    print("🐳 容器列表:")
    print(out or "   (无)")

def cmd_docker_logs(args):
    out, err, code = run(f"docker logs {args.container} --tail {args.lines}")
    print(f"📋 {args.container} 日志:")
    print(out or err)

def cmd_docker_stats(args):
    out, _, _ = run("docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}'")
    print("📊 容器资源:")
    print(out or "   (无)")

def cmd_docker_compose(args):
    cmd = f"cd {args.path} && docker compose {args.action}"
    if args.action == "up":
        cmd += " -d"
    print(f"🚀 docker compose {args.action}")
    out, err, code = run(cmd)
    print(out or err)

def cmd_system_info(args):
    print("💻 系统信息:")
    out, _, _ = run("uname -a")
    print(f"   OS: {out}")
    out, _, _ = run("nproc")
    print(f"   CPU: {out} 核")
    out, _, _ = run("df -h / | tail -1")
    parts = out.split()
    if len(parts) >= 5:
        print(f"   磁盘: {parts[2]}/{parts[1]} ({parts[4]})")

def cmd_disk_usage(args):
    out, _, _ = run(f"du -sh {args.path}/* 2>/dev/null | sort -hr | head -15")
    print(f"💾 磁盘使用 ({args.path}):")
    print(out or "   (空)")

def cmd_port_check(args):
    out, _, _ = run(f"ss -tlnp 2>/dev/null | grep :{args.port} || echo '端口未占用'")
    print(f"🔌 端口 {args.port}:")
    print(out)

def cmd_process_list(args):
    if args.filter:
        cmd = f"ps aux | grep -i {args.filter} | grep -v grep | head -10"
    else:
        cmd = "ps aux --sort=-%mem | head -10"
    out, _, _ = run(cmd)
    print("📋 进程:")
    print(out or "   (无)")

def cmd_backup(args):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    name = f"{Path(args.source).name}_{ts}.tar.gz"
    dest = Path(args.dest) / name
    Path(args.dest).mkdir(parents=True, exist_ok=True)
    print(f"📦 备份: {args.source} -> {dest}")
    _, err, code = run(f"tar -czf {dest} -C {Path(args.source).parent} {Path(args.source).name}")
    print("✅ 完成" if code == 0 else f"❌ {err}")

def cmd_health(args):
    print("🏥 健康检查:")
    _, _, code = run("docker info")
    print(f"   Docker: {'✅' if code == 0 else '❌'}")
    out, _, _ = run("df / | tail -1")
    parts = out.split()
    usage = int(parts[4].replace("%","")) if len(parts) >= 5 else 0
    print(f"   磁盘: {'✅' if usage < 80 else '⚠️'} {parts[4] if len(parts) >= 5 else 'N/A'}")

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    
    sub.add_parser("docker-ps")
    
    s = sub.add_parser("docker-logs")
    s.add_argument("--container", "-c", required=True)
    s.add_argument("--lines", "-l", type=int, default=50)
    
    sub.add_parser("docker-stats")
    
    s = sub.add_parser("docker-compose")
    s.add_argument("--path", "-p", required=True)
    s.add_argument("--action", "-a", default="up")
    
    sub.add_parser("system-info")
    
    s = sub.add_parser("disk-usage")
    s.add_argument("--path", "-p", default="/")
    
    s = sub.add_parser("port-check")
    s.add_argument("--port", type=int, required=True)
    
    s = sub.add_parser("process-list")
    s.add_argument("--filter", "-f", default="")
    
    s = sub.add_parser("backup")
    s.add_argument("--source", "-s", required=True)
    s.add_argument("--dest", "-d", required=True)
    
    sub.add_parser("health")
    
    args = p.parse_args()
    if not args.cmd:
        p.print_help()
        return
    
    cmds = {"docker-ps": cmd_docker_ps, "docker-logs": cmd_docker_logs,
            "docker-stats": cmd_docker_stats, "docker-compose": cmd_docker_compose,
            "system-info": cmd_system_info, "disk-usage": cmd_disk_usage,
            "port-check": cmd_port_check, "process-list": cmd_process_list,
            "backup": cmd_backup, "health": cmd_health}
    cmds[args.cmd](args)

if __name__ == "__main__":
    main()
