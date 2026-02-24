#!/usr/bin/env python3
"""每日简报工具"""

import json
import sys
import argparse
import subprocess
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime


def get_weather(city="shanghai"):
    """获取天气 - 优先用curl（更稳定），fallback到urllib"""
    # 方案1：curl（强制IPv4，更稳定）
    try:
        safe_city = urllib.parse.quote(city)
        result = subprocess.run(
            ["curl", "-4", "-sf", "--max-time", "10",
             f"http://wttr.in/{safe_city}?format=j1&lang=zh"],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0 and result.stdout.strip():
            data = json.loads(result.stdout)
            return format_weather(city, data)
    except Exception:
        pass

    # 方案2：urllib fallback
    try:
        safe_city = urllib.parse.quote(city)
        url = f"http://wttr.in/{safe_city}?format=j1&lang=zh"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return format_weather(city, data)
    except Exception as e:
        pass

    # 方案3：简洁格式（最轻量）
    try:
        result = subprocess.run(
            ["curl", "-4", "-sf", "--max-time", "8",
             f"http://wttr.in/{urllib.parse.quote(city)}?format=%l:+%c+%t+%h+%w&lang=zh"],
            capture_output=True, text=True, timeout=12
        )
        if result.returncode == 0 and result.stdout.strip():
            return f"🌤️ {result.stdout.strip()}"
    except Exception:
        pass

    return f"🌤️ {city} 天气获取失败（网络超时，稍后再试）"


def format_weather(city, data):
    """格式化天气数据"""
    current = data["current_condition"][0]
    today = data["weather"][0]

    temp = current.get("temp_C", "?")
    feels = current.get("FeelsLikeC", "?")
    desc_list = current.get("lang_zh", current.get("weatherDesc", []))
    if desc_list and isinstance(desc_list[0], dict):
        desc = desc_list[0].get("value", "未知")
    else:
        desc = "未知"
    humidity = current.get("humidity", "?")
    wind = current.get("windspeedKmph", "?")
    max_t = today.get("maxtempC", "?")
    min_t = today.get("mintempC", "?")

    return (
        f"🌤️ {city}天气\n"
        f"   当前: {desc} {temp}°C（体感 {feels}°C）\n"
        f"   温度: {min_t}°C ~ {max_t}°C\n"
        f"   湿度: {humidity}%  风速: {wind}km/h"
    )


def get_hackernews(count=10):
    """获取 HackerNews 热帖"""
    try:
        url = "https://hacker-news.firebaseio.com/v0/topstories.json"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            ids = json.loads(resp.read().decode("utf-8"))[:count]

        lines = ["🔥 HackerNews 热帖"]
        for i, item_id in enumerate(ids, 1):
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
                req2 = urllib.request.Request(item_url, headers={"User-Agent": "curl/7.0"})
                with urllib.request.urlopen(req2, timeout=5) as resp2:
                    item = json.loads(resp2.read().decode("utf-8"))
                title = item.get("title", "无标题")
                score = item.get("score", 0)
                link = item.get("url", f"https://news.ycombinator.com/item?id={item_id}")
                lines.append(f"   {i}. [{score}⬆] {title}")
                lines.append(f"      {link}")
            except:
                continue

        return "\n".join(lines)
    except Exception as e:
        return f"🔥 HackerNews 获取失败: {e}"


def get_tech_news():
    """获取科技新闻摘要"""
    try:
        url = "https://hacker-news.firebaseio.com/v0/newstories.json"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            ids = json.loads(resp.read().decode("utf-8"))[:8]

        lines = ["💻 最新科技动态"]
        for i, item_id in enumerate(ids, 1):
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
                req2 = urllib.request.Request(item_url, headers={"User-Agent": "curl/7.0"})
                with urllib.request.urlopen(req2, timeout=5) as resp2:
                    item = json.loads(resp2.read().decode("utf-8"))
                title = item.get("title", "无标题")
                link = item.get("url", "")
                if link:
                    lines.append(f"   {i}. {title}")
                    lines.append(f"      {link}")
            except:
                continue

        return "\n".join(lines)
    except Exception as e:
        return f"💻 科技新闻获取失败: {e}"


def full_brief(city="shanghai", hn_count=10):
    """完整简报"""
    now = datetime.now()
    header = (
        f"📰 每日简报 — {now.strftime('%Y年%m月%d日 %A')}\n"
        f"{'═' * 40}"
    )

    sections = [
        header,
        "",
        get_weather(city),
        "",
        get_hackernews(hn_count),
        "",
        get_tech_news(),
        "",
        f"{'═' * 40}",
        f"⏰ 生成时间: {now.strftime('%H:%M')}",
    ]

    print("\n".join(sections))


def main():
    parser = argparse.ArgumentParser(description="每日简报")
    sub = parser.add_subparsers(dest="action")

    p_all = sub.add_parser("all", help="完整简报")
    p_all.add_argument("--city", default="shanghai", help="城市（英文名）")
    p_all.add_argument("--count", type=int, default=10, help="HN条数")

    p_weather = sub.add_parser("weather", help="仅天气")
    p_weather.add_argument("--city", default="shanghai", help="城市（英文名）")

    p_hn = sub.add_parser("hackernews", help="仅HackerNews")
    p_hn.add_argument("--count", type=int, default=10, help="条数")

    p_tech = sub.add_parser("tech", help="仅科技新闻")

    args = parser.parse_args()

    if args.action == "all":
        full_brief(args.city, args.count)
    elif args.action == "weather":
        print(get_weather(args.city))
    elif args.action == "hackernews":
        print(get_hackernews(args.count))
    elif args.action == "tech":
        print(get_tech_news())
    else:
        full_brief()


if __name__ == "__main__":
    main()
