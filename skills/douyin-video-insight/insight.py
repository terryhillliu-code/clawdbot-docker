#!/usr/bin/env python3
"""
视频洞察 v2.0 - 下载、转录、AI分析
支持：YouTube / Bilibili / 抖音
"""

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

CACHE_DIR = Path("/root/workspace/data/douyin_cache")
ENV_FILE = "/root/workspace/secrets/.env"
DASHSCOPE_API_URL = "https://coding.dashscope.aliyuncs.com/v1/chat/completions"
DEFAULT_MODEL = "qwen3.5-plus"
DEFAULT_WHISPER_MODEL = "small"

CHUNK_PROMPT = """你是视频内容分析专家。分析以下转录文本。
时间范围: {time_range}
转录: {transcript}

用JSON返回: {{"title":"主题","bullets":["要点1","要点2"],"key_quotes":["原话1"]}}"""

SUMMARY_PROMPT = """根据视频信息和分段分析生成报告。
视频信息: {video_info}
分段分析: {chunk_json_list}

生成Markdown报告：一句话总览、关键观点(5-10个)、重点章节、行动清单(3-5个)"""

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

def format_time(s):
    m, s = divmod(int(s), 60)
    return f"{m:02d}:{s:02d}"

def load_env():
    env = {}
    for p in [ENV_FILE, os.path.expanduser("~/tanwei-bot/.env")]:
        if os.path.exists(p):
            for line in open(p):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip().strip('"\'')
    return env

def get_api_key():
    k = os.environ.get("CODING_PLAN_API_KEY")
    if k: return k
    env = load_env()
    return env.get("CODING_PLAN_API_KEY") or env.get("DASHSCOPE_API_KEY")

def sanitize_filename(name, max_len=40):
    if not name: return ""
    name = re.sub(r'[\\/*?:"<>|\n\r\t#@]', "", name)
    name = re.sub(r'\s+', " ", name).strip()
    return name[:max_len] if len(name) > max_len else name

def rename_video(video_path, info, timestamp):
    video_path = Path(video_path)
    author = sanitize_filename(info.get("uploader", ""), 15) or "未知"
    title = sanitize_filename(info.get("title", ""), 35)
    date = timestamp[:8]
    new_name = f"{author}_{title}_{date}.mp4" if title else f"{author}_{date}.mp4"
    new_path = video_path.parent / new_name
    if video_path.exists() and str(video_path) != str(new_path):
        video_path.rename(new_path)
        log(f"视频重命名: {new_name}")
        return new_path
    return video_path

def call_llm(prompt, max_tokens=2000):
    import httpx
    api_key = get_api_key()
    with httpx.Client(timeout=120) as c:
        r = c.post(DASHSCOPE_API_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            json={"model": DEFAULT_MODEL, "messages": [{"role": "user", "content": prompt}], "max_tokens": max_tokens})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

def resolve_short_link(url):
    if "v.douyin.com" not in url: return url
    log("解析短链...")
    try:
        r = subprocess.run(["curl", "-sI", "-L", "-m", "10", url], capture_output=True, text=True, timeout=15)
        m = re.search(r"video/(\d+)", r.stdout)
        if m:
            full = f"https://www.douyin.com/video/{m.group(1)}"
            log(f"短链解析: {full}")
            return full
    except: pass
    return url

async def download_douyin_video(url, output_dir):
    from playwright.async_api import async_playwright
    import aiohttp
    url = resolve_short_link(url)
    log("浏览器解析...")
    info = {"title": "", "uploader": "", "duration": 0}
    video_url = None
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(user_agent="Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36", viewport={"width": 390, "height": 844})
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)
            html = await page.content()
            m = re.search(r"video/(\d+)", page.url) or re.search(r"video/(\d+)", html)
            if not m: raise RuntimeError("无法提取视频ID")
            vid = m.group(1)
            log(f"视频ID: {vid}")
            if f"/video/{vid}" not in page.url:
                await page.goto(f"https://www.douyin.com/video/{vid}", wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(5000)
                html = await page.content()
            tm = re.search(r'"desc"\s*:\s*"(.*?)"', html)
            if tm: info["title"] = tm.group(1).replace("\\n", " ")
            am = re.search(r'"nickname"\s*:\s*"(.*?)"', html)
            if am: info["uploader"] = am.group(1)
            for pat in [r'"play_addr".*?"url_list":\["(.*?)"', r'src="(https?://[^"]*\.mp4[^"]*)"']:
                ms = re.findall(pat, html)
                if ms: video_url = ms[0].replace(r"\u002F", "/"); break
        finally:
            await browser.close()
    
    if not video_url: raise RuntimeError("无法提取视频链接")
    video_url = video_url.replace("/playwm/", "/play/")
    log(f"标题: {info['title'][:40]}")
    log(f"作者: {info['uploader']}")
    log("下载视频...")
    video_path = output_dir / "video.mp4"
    async with aiohttp.ClientSession() as s:
        async with s.get(video_url, headers={"Referer": "https://www.douyin.com/"}, timeout=aiohttp.ClientTimeout(total=120)) as r:
            if r.status != 200: raise RuntimeError(f"下载失败: {r.status}")
            with open(video_path, "wb") as f:
                while True:
                    chunk = await r.content.read(8192)
                    if not chunk: break
                    f.write(chunk)
    log(f"下载完成: {video_path.stat().st_size // 1024}KB")
    return {"video_path": video_path, "info": info}

def download_ytdlp(url, output_dir):
    log("yt-dlp 下载...")
    video_path = output_dir / "video.mp4"
    subprocess.run(["yt-dlp", "-f", "best[ext=mp4]/best", "-o", str(video_path), url], check=True, capture_output=True)
    return {"video_path": video_path, "info": {"title": "", "uploader": ""}}

def download_video(url, output_dir):
    log(f"下载: {url}")
    if "douyin.com" in url:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try: return loop.run_until_complete(download_douyin_video(url, output_dir))
        finally: loop.close()
    return download_ytdlp(url, output_dir)

def extract_audio(video_path, output_dir):
    log("提取音频...")
    audio_path = output_dir / "audio.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(video_path), "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", str(audio_path)], capture_output=True, check=True)
    return audio_path

def transcribe_audio(audio_path, output_dir, model_name):
    log(f"转录 (模型: {model_name})...")
    from faster_whisper import WhisperModel
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(str(audio_path), language="zh")
    segments = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segs]
    log(f"转录完成: {len(segments)} 段")
    with open(output_dir / "transcript.json", "w", encoding="utf-8") as f:
        json.dump(segments, f, ensure_ascii=False, indent=2)
    return segments

def chunk_segments(segments, chunk_duration=180):
    if not segments: return []
    chunks, cur, start = [], [], segments[0]["start"]
    for s in segments:
        cur.append(s)
        if s["end"] - start >= chunk_duration:
            chunks.append({"start": start, "end": s["end"], "segments": cur})
            cur, start = [], s["end"]
    if cur: chunks.append({"start": start, "end": cur[-1]["end"], "segments": cur})
    return chunks

def analyze_chunk(chunk, i):
    tr = f"{format_time(chunk['start'])}-{format_time(chunk['end'])}"
    log(f"分析 Chunk {i+1}: {tr}")
    txt = " ".join([s["text"] for s in chunk["segments"]])
    r = call_llm(CHUNK_PROMPT.format(time_range=tr, transcript=txt[:3000]))
    r = re.sub(r'^```json\s*', '', r)
    r = re.sub(r'\n?```$', '', r)
    try: return {**json.loads(r), "range": tr}
    except: return {"range": tr, "title": f"片段{i+1}", "bullets": [], "key_quotes": []}

def generate_report(chunks_analysis, video_info, include_transcript, segments):
    log("生成报告...")
    info_str = f"标题:{video_info.get('title','?')} 作者:{video_info.get('uploader','?')} 时长:{format_time(video_info.get('duration',0))}"
    report = call_llm(SUMMARY_PROMPT.format(video_info=info_str, chunk_json_list=json.dumps(chunks_analysis, ensure_ascii=False)), max_tokens=4000)
    if include_transcript and segments:
        report += "\n\n---\n## 全量转录\n" + "\n".join([f"[{format_time(s['start'])}] {s['text']}" for s in segments])
    return report

def process_video(url, whisper_model=DEFAULT_WHISPER_MODEL, include_transcript=False):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_dir = CACHE_DIR / ts
    work_dir.mkdir(exist_ok=True)
    log(f"工作目录: {work_dir}")
    
    result = download_video(url, work_dir)
    video_path = rename_video(result["video_path"], result["info"], ts)
    audio_path = extract_audio(video_path, work_dir)
    segments = transcribe_audio(audio_path, work_dir, whisper_model)
    if not segments: raise RuntimeError("转录为空")
    
    chunks = chunk_segments(segments)
    log(f"共 {len(chunks)} 个 chunk")
    chunks_analysis = [analyze_chunk(c, i) for i, c in enumerate(chunks)]
    
    report = generate_report(chunks_analysis, result["info"], include_transcript, segments)
    (work_dir / "report.md").write_text(report, encoding="utf-8")
    log(f"完成: {video_path.name}")
    return report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--whisper-model", default=DEFAULT_WHISPER_MODEL)
    p.add_argument("--include-transcript", action="store_true")
    args = p.parse_args()
    try:
        report = process_video(args.url, args.whisper_model, args.include_transcript)
        print("\n" + "="*60 + "\n" + report)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
