#!/usr/bin/env python3
"""每日简报工具"""

import json
import sys
import argparse
import subprocess
import urllib.request
import urllib.error
import urllib.parse
import os
from datetime import datetime

# Dashscope API key for translation - 硬编码以确保可用
DASHSCOPE_API_KEY = "sk-70d377bd717b4f8abe405bff72427147"


def translate_text(text: str) -> str:
    """使用 Dashscope API 翻译文本为中文"""
    if not DASHSCOPE_API_KEY or not text:
        return ""
    
    try:
        import http.client
        import json
        
        body = {
            "model": "qwen-turbo",
            "input": {
                "messages": [
                    {"role": "system", "content": "你是专业翻译，将英文科技新闻标题翻译成流畅的中文。要求：1)保持原意 2)简洁明了 3)只返回翻译，不要解释。"},
                    {"role": "user", "content": f"请将以下英文标题翻译成中文：{text[:100]}"}
                ]
            }
        }
        
        conn = http.client.HTTPSConnection("dashscope.aliyuncs.com", timeout=8)
        conn.request(
            "POST",
            "/api/v1/services/aigc/text-generation/generation",
            body=json.dumps(body),
            headers={
                "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
                "Content-Type": "application/json"
            }
        )
        resp = conn.getresponse()
        result = json.loads(resp.read().decode("utf-8"))
        conn.close()
        
        # Dashscope 成功响应包含 output.text
        if "output" in result and "text" in result["output"]:
            translation = result["output"]["text"].strip().strip('"\'')
            # 如果翻译和原文一样或太短，返回空
            if not translation or translation == text[:len(translation)]:
                return ""
            return translation
    except Exception as e:
        pass
    
    return ""


def get_weather(city="hangzhou"):
    """获取天气 - 优先用 curl（更稳定），fallback 到 urllib"""
    # 方案 1：curl（强制 IPv4，更稳定）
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

    # 方案 2：urllib fallback
    try:
        safe_city = urllib.parse.quote(city)
        url = f"http://wttr.in/{safe_city}?format=j1&lang=zh"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return format_weather(city, data)
    except Exception as e:
        pass

    # 方案 3：简洁格式（最轻量）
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
    """格式化天气数据，包含当前天气和未来三天预报"""
    current = data["current_condition"][0]
    weather_days = data.get("weather", [])
    
    temp = current.get("temp_C", "?")
    feels = current.get("FeelsLikeC", "?")
    desc_list = current.get("lang_zh", current.get("weatherDesc", []))
    if desc_list and isinstance(desc_list[0], dict):
        desc = desc_list[0].get("value", "未知")
    else:
        desc = "未知"
    humidity = current.get("humidity", "?")
    wind = current.get("windspeedKmph", "?")
    
    lines = [f"🌤️ {city}天气"]
    lines.append(f"   当前：{desc} {temp}°C（体感 {feels}°C）")
    lines.append(f"   湿度：{humidity}%  风速：{wind}km/h")
    
    # 添加未来三天预报
    if len(weather_days) >= 3:
        lines.append("   未来三天预报：")
        for i, day in enumerate(weather_days[:3]):
            date_str = day.get("date", "?")
            try:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                weekday = ["一", "二", "三", "四", "五", "六", "日"][date_obj.weekday()]
                if i == 0:
                    day_label = "今天"
                elif i == 1:
                    day_label = "明天"
                else:
                    day_label = f"周{weekday}"
            except:
                day_label = date_str
            
            max_t = day.get("maxtempC", "?")
            min_t = day.get("mintempC", "?")
            # 尝试多种可能的中文描述字段
            day_desc = "未知"
            for key in ["lang_zh", "weatherDesc"]:
                desc_list = day.get(key, [])
                if desc_list and isinstance(desc_list[0], dict):
                    day_desc = desc_list[0].get("value", "未知")
                    break
                elif desc_list and isinstance(desc_list[0], str):
                    day_desc = desc_list[0]
                    break
            # 如果还是未知，尝试从 hourly 数据获取
            if day_desc == "未知" and "hourly" in day:
                hourly = day["hourly"]
                if hourly and len(hourly) > 0 and isinstance(hourly[0], dict):
                    for key in ["lang_zh", "weatherDesc"]:
                        hdesc = hourly[0].get(key, [])
                        if hdesc and isinstance(hdesc[0], dict):
                            day_desc = hdesc[0].get("value", "未知")
                            break
            
            lines.append(f"   {day_label}: {day_desc} {min_t}°C ~ {max_t}°C")
    
    return "\n".join(lines)


def get_hackernews(count=8):
    """获取 HackerNews 热帖"""
    try:
        url = "https://hacker-news.firebaseio.com/v0/topstories.json"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            ids = json.loads(resp.read().decode("utf-8"))[:count]

        lines = ["🔥 HackerNews 热帖"]
        for i, item_id in enumerate(ids, 1):
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
                req2 = urllib.request.Request(item_url, headers={"User-Agent": "curl/7.0"})
                with urllib.request.urlopen(req2, timeout=2) as resp2:
                    item = json.loads(resp2.read().decode("utf-8"))
                title = item.get("title", "无标题")
                score = item.get("score", 0)
                link = item.get("url", f"https://news.ycombinator.com/item?id={item_id}")
                # 提取域名作为链接文本
                domain = link.split("//")[-1].split("/")[0] if link else "news.ycombinator.com"
                
                # 翻译标题
                zh_title = translate_text(title)
                
                if zh_title:
                    lines.append(f"   {i}. [{score}⬆] {title}")
                    lines.append(f"      **中文**: {zh_title}")
                    lines.append(f"      🔗 [{domain}]({link})")
                else:
                    lines.append(f"   {i}. [{score}⬆] {title}")
                    lines.append(f"      🔗 [{domain}]({link})")
            except:
                continue

        return "\n".join(lines)
    except Exception as e:
        return f"🔥 HackerNews 获取失败：{e}"


def get_tech_news():
    """获取科技新闻摘要"""
    try:
        url = "https://hacker-news.firebaseio.com/v0/newstories.json"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            ids = json.loads(resp.read().decode("utf-8"))[:6]

        lines = ["💻 最新科技动态"]
        for i, item_id in enumerate(ids, 1):
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
                req2 = urllib.request.Request(item_url, headers={"User-Agent": "curl/7.0"})
                with urllib.request.urlopen(req2, timeout=2) as resp2:
                    item = json.loads(resp2.read().decode("utf-8"))
                title = item.get("title", "无标题")
                link = item.get("url", "")
                if link:
                    # 提取域名作为链接文本
                    domain = link.split("//")[-1].split("/")[0] if link else "链接"
                    
                    # 翻译标题
                    zh_title = translate_text(title)
                    
                    if zh_title:
                        lines.append(f"   {i}. {title}")
                        lines.append(f"      **中文**: {zh_title}")
                        lines.append(f"      🔗 [{domain}]({link})")
                    else:
                        lines.append(f"   {i}. {title}")
                        lines.append(f"      🔗 [{domain}]({link})")
            except:
                continue

        return "\n".join(lines)
    except Exception as e:
        return f"💻 科技新闻获取失败：{e}"


def get_trend_summary(hn_count=6, tech_count=6):
    """生成趋势概要总结"""
    try:
        # 获取热门新闻用于分析趋势
        url = "https://hacker-news.firebaseio.com/v0/topstories.json"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            ids = json.loads(resp.read().decode("utf-8"))[:hn_count]
        
        # 收集标题进行分析
        titles = []
        topics = {}
        for item_id in ids:
            try:
                item_url = f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
                req2 = urllib.request.Request(item_url, headers={"User-Agent": "curl/7.0"})
                with urllib.request.urlopen(req2, timeout=2) as resp2:
                    item = json.loads(resp2.read().decode("utf-8"))
                title = item.get("title", "").lower()
                score = item.get("score", 0)
                if title:
                    titles.append((title, score))
                    # 简单关键词分类
                    keywords = {
                        "AI/ML": ["ai", "ml", "llm", "gpt", "model", "neural", "learning", "transformer"],
                        "安全": ["security", "hack", "breach", "vulnerability", "attack"],
                        "开源": ["open source", "github", "release", "version"],
                        "创业/商业": ["startup", "funding", "acquisition", "ipo", "company"],
                        "硬件": ["chip", "gpu", "cpu", "hardware", "apple", "nvidia"],
                        "数据/隐私": ["data", "privacy", "gdpr", "tracking"],
                    }
                    for topic, words in keywords.items():
                        if any(word in title for word in words):
                            topics[topic] = topics.get(topic, 0) + score
            except:
                continue
        
        # 生成趋势总结
        lines = ["📊 今日趋势概要"]
        
        if topics:
            # 按热度排序
            sorted_topics = sorted(topics.items(), key=lambda x: x[1], reverse=True)
            lines.append("   热门话题：")
            for topic, score in sorted_topics[:4]:
                lines.append(f"   • {topic}（热度：{score}）")
        else:
            lines.append("   暂无明显趋势")
        
        # 添加简要分析
        lines.append("   分析建议：")
        if "AI/ML" in topics and topics["AI/ML"] > sum(topics.values()) * 0.3:
            lines.append("   • AI/ML 领域今日讨论热度较高，建议关注相关技术动态")
        if "安全" in topics and topics["安全"] > 500:
            lines.append("   • 安全话题热度上升，可能有重要安全事件发生")
        if "硬件" in topics and topics["硬件"] > 500:
            lines.append("   • 硬件领域有热门讨论，可能涉及新品发布或技术突破")
        
        lines.append("   （基于 HackerNews 热度分析）")
        
        return "\n".join(lines)
    except Exception as e:
        return f"📊 趋势分析暂时 unavailable（{e}）"


def full_brief(city="hangzhou", hn_count=10):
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
        get_trend_summary(hn_count),
        "",
        get_hackernews(hn_count),
        "",
        get_tech_news(),
        "",
        f"{'═' * 40}",
        f"⏰ 生成时间：{now.strftime('%H:%M')}",
    ]

    print("\n".join(sections))


def main():
    parser = argparse.ArgumentParser(description="每日简报")
    sub = parser.add_subparsers(dest="action")

    p_all = sub.add_parser("all", help="完整简报")
    p_all.add_argument("--city", default="hangzhou", help="城市（英文名）")
    p_all.add_argument("--count", type=int, default=10, help="HN 条数")

    p_weather = sub.add_parser("weather", help="仅天气")
    p_weather.add_argument("--city", default="hangzhou", help="城市（英文名）")

    p_hn = sub.add_parser("hackernews", help="仅 HackerNews")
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
