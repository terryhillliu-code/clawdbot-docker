#!/usr/bin/env python3
"""定时任务管理"""

import json
import argparse
import uuid
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path("/root/downloads/scheduler")
TASKS_FILE = DATA_DIR / "tasks.json"


def init():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not TASKS_FILE.exists():
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def load_tasks():
    init()
    with open(TASKS_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_tasks(tasks):
    with open(TASKS_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)


def add_task(task_type, time_str, message, cmd=None, day=None):
    """添加任务"""
    tasks = load_tasks()

    task_id = uuid.uuid4().hex[:8]
    now = datetime.now()

    task = {
        "id": task_id,
        "type": task_type,
        "message": message,
        "cmd": cmd,
        "status": "active",
        "created": now.isoformat(),
    }

    if task_type == "once":
        try:
            target = datetime.strptime(time_str, "%Y-%m-%d %H:%M")
        except ValueError:
            target = parse_relative_time(time_str)
            if not target:
                print(f"❌ 时间格式错误: {time_str}")
                print("   支持格式: '2026-02-13 09:00' 或 '3h' '30m' '1d'")
                return
        task["trigger_time"] = target.isoformat()

    elif task_type == "daily":
        task["daily_time"] = time_str
        today = now.strftime("%Y-%m-%d")
        next_trigger = datetime.strptime(f"{today} {time_str}", "%Y-%m-%d %H:%M")
        if next_trigger <= now:
            next_trigger += timedelta(days=1)
        task["next_trigger"] = next_trigger.isoformat()

    elif task_type == "weekly":
        task["weekly_day"] = int(day) if day else 1
        task["daily_time"] = time_str
        target_day = int(day) if day else 1
        days_ahead = target_day - now.isoweekday()
        if days_ahead < 0:
            days_ahead += 7
        next_date = now + timedelta(days=days_ahead)
        next_trigger = datetime.strptime(
            f"{next_date.strftime('%Y-%m-%d')} {time_str}", "%Y-%m-%d %H:%M"
        )
        if next_trigger <= now:
            next_trigger += timedelta(weeks=1)
        task["next_trigger"] = next_trigger.isoformat()

    tasks.append(task)
    save_tasks(tasks)

    day_names = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}

    print(f"✅ 任务已创建")
    print(f"   ID: {task_id}")
    print(f"   类型: {task_type}")
    print(f"   内容: {message}")
    if task_type == "once":
        print(f"   触发时间: {task['trigger_time'][:16]}")
    elif task_type == "daily":
        print(f"   每天: {time_str}")
    elif task_type == "weekly":
        print(f"   每{day_names.get(int(day), day)}: {time_str}")
    if cmd:
        print(f"   命令: {cmd}")


def parse_relative_time(s):
    """解析相对时间: 3h, 30m, 1d"""
    s = s.strip().lower()
    now = datetime.now()
    try:
        if s.endswith("h"):
            return now + timedelta(hours=int(s[:-1]))
        elif s.endswith("m"):
            return now + timedelta(minutes=int(s[:-1]))
        elif s.endswith("d"):
            return now + timedelta(days=int(s[:-1]))
    except ValueError:
        pass
    return None


def list_tasks():
    """列出所有任务"""
    tasks = load_tasks()
    active = [t for t in tasks if t["status"] == "active"]
    done = [t for t in tasks if t["status"] == "done"]

    day_names = {1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}

    if not active and not done:
        print("📭 暂无定时任务")
        return

    if active:
        print(f"⏰ 活跃任务 ({len(active)}):\n")
        for t in active:
            print(f"  [{t['id']}] {t['message']}")
            if t["type"] == "once":
                print(f"         一次性 → {t['trigger_time'][:16]}")
            elif t["type"] == "daily":
                print(f"         每天 {t['daily_time']}")
            elif t["type"] == "weekly":
                d = day_names.get(t.get("weekly_day", 1), "?")
                print(f"         每{d} {t['daily_time']}")
            if t.get("cmd"):
                print(f"         命令: {t['cmd']}")
            print()

    if done:
        print(f"✅ 已完成 ({len(done)}):\n")
        for t in done[-5:]:
            print(f"  [{t['id']}] {t['message']}")
        print()


def check_tasks():
    """检查到期的任务"""
    tasks = load_tasks()
    now = datetime.now()
    triggered = []

    for task in tasks:
        if task["status"] != "active":
            continue

        if task["type"] == "once":
            trigger_time = datetime.fromisoformat(task["trigger_time"])
            if now >= trigger_time:
                triggered.append(task)
                task["status"] = "done"
                task["triggered_at"] = now.isoformat()

        elif task["type"] == "daily":
            next_trigger = datetime.fromisoformat(task.get("next_trigger", now.isoformat()))
            if now >= next_trigger:
                triggered.append(task)
                tomorrow = now + timedelta(days=1)
                task["next_trigger"] = datetime.strptime(
                    f"{tomorrow.strftime('%Y-%m-%d')} {task['daily_time']}",
                    "%Y-%m-%d %H:%M"
                ).isoformat()
                task["last_triggered"] = now.isoformat()

        elif task["type"] == "weekly":
            next_trigger = datetime.fromisoformat(task.get("next_trigger", now.isoformat()))
            if now >= next_trigger:
                triggered.append(task)
                next_week = now + timedelta(weeks=1)
                task["next_trigger"] = datetime.strptime(
                    f"{next_week.strftime('%Y-%m-%d')} {task['daily_time']}",
                    "%Y-%m-%d %H:%M"
                ).isoformat()
                task["last_triggered"] = now.isoformat()

    save_tasks(tasks)

    if not triggered:
        print("✅ 当前没有到期的任务")
        return

    print(f"🔔 有 {len(triggered)} 条到期提醒:\n")
    for t in triggered:
        print(f"  ⏰ {t['message']}")
        if t.get("cmd"):
            print(f"     需执行: {t['cmd']}")
        print()


def remove_task(task_id):
    """删除任务"""
    tasks = load_tasks()
    found = None
    for t in tasks:
        if t["id"] == task_id:
            found = t
            break

    if not found:
        print(f"❌ 未找到任务 {task_id}")
        return

    tasks = [t for t in tasks if t["id"] != task_id]
    save_tasks(tasks)
    print(f"✅ 已删除任务「{found['message']}」")


def main():
    parser = argparse.ArgumentParser(description="定时任务管理")
    sub = parser.add_subparsers(dest="action")

    p_add = sub.add_parser("add", help="添加任务")
    p_add.add_argument("--type", required=True, choices=["once", "daily", "weekly"])
    p_add.add_argument("--time", required=True, help="时间 (HH:MM 或 YYYY-MM-DD HH:MM 或 3h)")
    p_add.add_argument("--message", required=True, help="提醒内容")
    p_add.add_argument("--cmd", default=None, help="要执行的命令")
    p_add.add_argument("--day", default=None, help="周几 (1-7, 仅weekly)")

    sub.add_parser("list", help="列出任务")
    sub.add_parser("check", help="检查到期任务")

    p_rm = sub.add_parser("remove", help="删除任务")
    p_rm.add_argument("--id", required=True, help="任务ID")

    args = parser.parse_args()

    if args.action == "add":
        add_task(args.type, args.time, args.message, args.cmd, args.day)
    elif args.action == "list":
        list_tasks()
    elif args.action == "check":
        check_tasks()
    elif args.action == "remove":
        remove_task(args.id)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
