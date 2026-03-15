#!/usr/bin/env python3
"""arXiv 论文追踪 v2 - 搜索/下载/每日精选"""
import argparse, json, sys, os, re
from urllib.request import Request, urlopen
from urllib.parse import quote
from datetime import datetime, timedelta
import xml.etree.ElementTree as ET

API = "http://export.arxiv.org/api/query"
DOWNLOAD_DIR = os.path.expanduser("~/arxiv_papers")

CATS = {
    "cs.AI": "人工智能",
    "cs.AR": "计算机架构", 
    "cs.LG": "机器学习",
    "cs.CL": "NLP/计算语言学",
    "cs.CV": "计算机视觉",
    "cs.DC": "分布式计算",
    "cs.NI": "网络架构",
    "cs.PF": "性能",
    "cs.CR": "安全",
    "stat.ML": "统计机器学习",
}

# AI/硬件架构师关注的关键词
ARCHITECT_KEYWORDS = [
    "LLM", "large language model", "transformer", "attention",
    "inference", "quantization", "pruning", "distillation",
    "GPU", "accelerator", "TPU", "NPU", "FPGA",
    "distributed", "parallel", "scaling", "efficient",
    "memory", "bandwidth", "latency", "throughput",
    "training", "optimization", "architecture",
    "diffusion", "multimodal", "reasoning", "agent",
    "mixture of experts", "MoE", "speculative decoding",
    "KV cache", "flash attention", "sparse",
    # 芯片封装相关
    "packaging", "advanced packaging", "chiplet", "interposer",
    "TSV", "through-silicon via", "CoWoS", "HBM", "high bandwidth memory",
    "3D IC", "2.5D", "die stacking", "wafer bonding", "RDL",
    "semiconductor packaging", "chip packaging", "bump", "microbump",
    "hybrid bonding", "silicon interconnect", "package integration",
]

def parse(xml):
    root = ET.fromstring(xml)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    papers = []
    for e in root.findall("a:entry", ns):
        pid = e.find("a:id", ns).text.split("/abs/")[-1] if e.find("a:id", ns) is not None else ""
        title = " ".join(e.find("a:title", ns).text.split()) if e.find("a:title", ns) is not None else ""
        summary = " ".join(e.find("a:summary", ns).text.split()) if e.find("a:summary", ns) is not None else ""
        authors = [a.find("a:name", ns).text for a in e.findall("a:author", ns) if a.find("a:name", ns) is not None]
        published = e.find("a:published", ns).text[:10] if e.find("a:published", ns) is not None else ""
        categories = [c.get("term") for c in e.findall("a:category", ns)]
        
        # 计算相关性得分
        score = 0
        text = (title + " " + summary).lower()
        matched_keywords = []
        for kw in ARCHITECT_KEYWORDS:
            if kw.lower() in text:
                score += 1
                matched_keywords.append(kw)
        
        papers.append({
            "id": pid,
            "title": title,
            "summary": summary[:600] + "..." if len(summary) > 600 else summary,
            "authors": authors[:5],
            "published": published,
            "categories": categories,
            "url": "https://arxiv.org/abs/" + pid,
            "pdf": "https://arxiv.org/pdf/" + pid + ".pdf",
            "relevance_score": score,
            "matched_keywords": matched_keywords[:5],
        })
    return papers


def search(query, limit=10):
    url = API + "?search_query=all:" + quote(query) + "&max_results=" + str(limit) + "&sortBy=submittedDate&sortOrder=descending"
    try:
        r = urlopen(Request(url, headers={"User-Agent": "arxiv-tracker/2.0"}), timeout=30)
        papers = parse(r.read().decode())
        papers.sort(key=lambda x: x["relevance_score"], reverse=True)
        return {"query": query, "count": len(papers), "papers": papers}
    except Exception as e:
        return {"error": str(e)}


def latest(category, limit=10):
    url = API + "?search_query=cat:" + category + "&max_results=" + str(limit) + "&sortBy=submittedDate&sortOrder=descending"
    try:
        r = urlopen(Request(url, headers={"User-Agent": "arxiv-tracker/2.0"}), timeout=30)
        papers = parse(r.read().decode())
        return {"category": category, "name": CATS.get(category, category), "count": len(papers), "papers": papers}
    except Exception as e:
        return {"error": str(e)}


def daily_picks(categories=None, min_score=2, limit=20):
    """获取每日精选论文（高相关性）"""
    if categories is None:
        categories = ["cs.AI", "cs.LG", "cs.AR", "cs.CL"]
    
    all_papers = []
    for cat in categories:
        url = API + "?search_query=cat:" + cat + "&max_results=50&sortBy=submittedDate&sortOrder=descending"
        try:
            r = urlopen(Request(url, headers={"User-Agent": "arxiv-tracker/2.0"}), timeout=30)
            papers = parse(r.read().decode())
            all_papers.extend(papers)
        except Exception as e:
            continue
    
    # 去重（按 id）
    seen = set()
    unique = []
    for p in all_papers:
        if p["id"] not in seen:
            seen.add(p["id"])
            unique.append(p)
    
    # 筛选高相关性
    picks = [p for p in unique if p["relevance_score"] >= min_score]
    picks.sort(key=lambda x: (-x["relevance_score"], x["published"]), reverse=False)
    picks = picks[:limit]
    
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "categories_scanned": categories,
        "total_scanned": len(unique),
        "picks_count": len(picks),
        "min_score": min_score,
        "papers": picks
    }


def download_paper(paper_id, output_dir=None):
    """下载单篇论文 PDF"""
    if output_dir is None:
        output_dir = DOWNLOAD_DIR
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 清理 paper_id
    paper_id = paper_id.strip()
    if paper_id.startswith("http"):
        paper_id = paper_id.split("/abs/")[-1].split("/pdf/")[-1]
    paper_id = paper_id.replace(".pdf", "")
    
    pdf_url = f"https://arxiv.org/pdf/{paper_id}.pdf"
    filename = paper_id.replace("/", "_").replace(".", "_") + ".pdf"
    filepath = os.path.join(output_dir, filename)
    
    if os.path.exists(filepath):
        return {"status": "exists", "path": filepath, "id": paper_id}
    
    try:
        req = Request(pdf_url, headers={"User-Agent": "arxiv-tracker/2.0"})
        resp = urlopen(req, timeout=60)
        with open(filepath, "wb") as f:
            f.write(resp.read())
        size_kb = os.path.getsize(filepath) // 1024
        return {"status": "downloaded", "path": filepath, "id": paper_id, "size_kb": size_kb}
    except Exception as e:
        return {"status": "failed", "error": str(e), "id": paper_id}


def download_daily(categories=None, min_score=2, max_papers=10):
    """下载每日精选论文"""
    picks = daily_picks(categories, min_score, max_papers)
    if "error" in picks:
        return picks
    
    today = datetime.now().strftime("%Y%m%d")
    output_dir = os.path.join(DOWNLOAD_DIR, today)
    os.makedirs(output_dir, exist_ok=True)
    
    results = []
    for paper in picks["papers"]:
        result = download_paper(paper["id"], output_dir)
        result["title"] = paper["title"][:80]
        result["score"] = paper["relevance_score"]
        results.append(result)
    
    # 生成摘要文件
    summary_path = os.path.join(output_dir, "README.txt")
    with open(summary_path, "w") as f:
        f.write(f"arXiv 每日精选 - {today}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"扫描分类: {', '.join(picks['categories_scanned'])}\n")
        f.write(f"扫描论文: {picks['total_scanned']} 篇\n")
        f.write(f"精选论文: {picks['picks_count']} 篇 (相关性 >= {min_score})\n")
        f.write("\n" + "=" * 60 + "\n\n")
        for i, paper in enumerate(picks["papers"], 1):
            f.write(f"{i}. {paper['title']}\n")
            f.write(f"   ID: {paper['id']}\n")
            f.write(f"   作者: {', '.join(paper['authors'][:3])}\n")
            f.write(f"   日期: {paper['published']}\n")
            f.write(f"   相关性: {paper['relevance_score']} ({', '.join(paper['matched_keywords'])})\n")
            f.write(f"   链接: {paper['url']}\n")
            f.write(f"   摘要: {paper['summary'][:200]}...\n")
            f.write("\n")
    
    downloaded = len([r for r in results if r["status"] == "downloaded"])
    existed = len([r for r in results if r["status"] == "exists"])
    failed = len([r for r in results if r["status"] == "failed"])
    
    return {
        "date": today,
        "output_dir": output_dir,
        "summary_file": summary_path,
        "total_picks": len(picks["papers"]),
        "downloaded": downloaded,
        "already_existed": existed,
        "failed": failed,
        "details": results
    }


def download_batch(paper_ids):
    """批量下载指定论文"""
    results = []
    for pid in paper_ids.split(","):
        pid = pid.strip()
        if pid:
            result = download_paper(pid)
            results.append(result)
    
    downloaded = len([r for r in results if r["status"] == "downloaded"])
    return {
        "total": len(results),
        "downloaded": downloaded,
        "output_dir": DOWNLOAD_DIR,
        "details": results
    }


def list_downloaded():
    """列出已下载的论文"""
    if not os.path.exists(DOWNLOAD_DIR):
        return {"papers": [], "count": 0}
    
    papers = []
    for root, dirs, files in os.walk(DOWNLOAD_DIR):
        for f in files:
            if f.endswith(".pdf"):
                path = os.path.join(root, f)
                size_kb = os.path.getsize(path) // 1024
                date_dir = os.path.basename(root) if root != DOWNLOAD_DIR else "misc"
                papers.append({
                    "filename": f,
                    "path": path,
                    "size_kb": size_kb,
                    "date": date_dir
                })
    
    papers.sort(key=lambda x: x["path"], reverse=True)
    total_mb = sum(p["size_kb"] for p in papers) / 1024
    
    return {
        "count": len(papers),
        "total_size_mb": round(total_mb, 1),
        "download_dir": DOWNLOAD_DIR,
        "papers": papers[:50]  # 只返回最近 50 篇
    }


def main():
    p = argparse.ArgumentParser(description="arXiv 论文追踪 v2")
    s = p.add_subparsers(dest="cmd")
    
    # 搜索
    s1 = s.add_parser("search", help="搜索论文")
    s1.add_argument("--query", required=True)
    s1.add_argument("--limit", type=int, default=10)
    
    # 最新
    s2 = s.add_parser("latest", help="分类最新论文")
    s2.add_argument("--category", required=True)
    s2.add_argument("--limit", type=int, default=10)
    
    # 每日精选
    s3 = s.add_parser("daily", help="每日精选（高相关性）")
    s3.add_argument("--categories", default="cs.AI,cs.LG,cs.AR,cs.CL", help="分类列表")
    s3.add_argument("--min-score", type=int, default=2, help="最低相关性分数")
    s3.add_argument("--limit", type=int, default=20)
    
    # 下载单篇
    s4 = s.add_parser("download", help="下载论文 PDF")
    s4.add_argument("--id", required=True, help="论文 ID 或 URL")
    
    # 下载每日精选
    s5 = s.add_parser("download-daily", help="下载每日精选论文")
    s5.add_argument("--categories", default="cs.AI,cs.LG,cs.AR,cs.CL")
    s5.add_argument("--min-score", type=int, default=2)
    s5.add_argument("--max", type=int, default=10, help="最多下载篇数")
    
    # 批量下载
    s6 = s.add_parser("download-batch", help="批量下载")
    s6.add_argument("--ids", required=True, help="逗号分隔的论文 ID")
    
    # 列出已下载
    s.add_parser("list", help="列出已下载论文")
    
    # 分类
    s.add_parser("categories", help="分类列表")
    
    a = p.parse_args()
    if not a.cmd:
        p.print_help()
        sys.exit(1)
    
    if a.cmd == "search":
        r = search(a.query, a.limit)
    elif a.cmd == "latest":
        r = latest(a.category, a.limit)
    elif a.cmd == "daily":
        cats = [c.strip() for c in a.categories.split(",")]
        r = daily_picks(cats, a.min_score, a.limit)
    elif a.cmd == "download":
        r = download_paper(a.id)
    elif a.cmd == "download-daily":
        cats = [c.strip() for c in a.categories.split(",")]
        r = download_daily(cats, a.min_score, a.max)
    elif a.cmd == "download-batch":
        r = download_batch(a.ids)
    elif a.cmd == "list":
        r = list_downloaded()
    elif a.cmd == "categories":
        r = {"categories": [{"id": k, "name": v} for k, v in CATS.items()]}
    
    print(json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
