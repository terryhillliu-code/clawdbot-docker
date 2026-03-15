import subprocess
import json
import datetime
import os

def get_arxiv_trend_summary(papers_data):
    """生成 arXiv 论文趋势总结（中文）"""
    if not papers_data or not papers_data.get("papers"):
        return ""
    
    papers = papers_data["papers"]
    lines = ["📊 **arXiv 今日趋势**"]
    
    # 分析研究领域分布
    topic_counts = {}
    for paper in papers:
        categories = paper.get("categories", [])
        for cat in categories:
            # 简化分类名称
            cat_map = {
                "cs.AI": "人工智能",
                "cs.LG": "机器学习",
                "cs.CV": "计算机视觉",
                "cs.CL": "自然语言处理",
                "cs.NE": "神经网络",
                "cs.RO": "机器人",
                "cs.SD": "语音",
                "cs.IR": "信息检索",
            }
            topic = cat_map.get(cat, cat)
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
    
    # 热门研究方向
    if topic_counts:
        sorted_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)
        lines.append("   **热门方向**: " + " → ".join([f"{t}({c}篇)" for t, c in sorted_topics[:4]]))
    
    # 分析关键词趋势
    keywords = {
        "视频生成": ["video", "generation", "diffusion", "helios"],
        "大模型优化": ["llm", "optimization", "pruning", "efficient", "grpo"],
        "智能体": ["agent", "memory", "experience", "long-horizon"],
        "安全对齐": ["safety", "adversarial", "robust", "alignment"],
        "科学发现": ["scientific", "discovery", "science"],
    }
    
    trend_topics = {}
    for paper in papers:
        title = paper.get("title", "").lower()
        summary = paper.get("summary", "").lower()
        score = paper.get("relevance_score", 0)
        
        for topic, words in keywords.items():
            if any(word in title or word in summary for word in words):
                trend_topics[topic] = trend_topics.get(topic, 0) + score
    
    if trend_topics:
        sorted_trends = sorted(trend_topics.items(), key=lambda x: x[1], reverse=True)
        lines.append("   **研究热点**: " + " • ".join([f"{t}" for t, _ in sorted_trends[:3]]))
    
    # 生成简要分析
    lines.append("   **洞察**: ")
    if "视频生成" in trend_topics:
        lines.append("   • 视频生成模型持续突破，实时生成为新方向")
    if "大模型优化" in trend_topics:
        lines.append("   • LLM 效率优化受关注，动态剪枝成热点")
    if "智能体" in trend_topics:
        lines.append("   • 长程任务智能体记忆机制获重视")
    if "安全对齐" in trend_topics:
        lines.append("   • 多模态智能体安全性研究升温")
    
    lines.append("")
    return "\n".join(lines)


def get_arxiv_papers():
    try:
        cmd = "python3 /root/workspace/skills/arxiv-tracker/arxiv.py daily --categories 'cs.AI,cs.LG,cs.CV,cs.CL' --min-score 2 --limit 5"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=45)
        if result.returncode != 0:
            return f"获取 arXiv 论文失败：命令返回码 {result.returncode}\n\n"
        papers_data = json.loads(result.stdout)
        
        # 生成趋势总结
        trend_summary = get_arxiv_trend_summary(papers_data)
        
        markdown_content = "### 📄 arXiv 近期热门论文精选\n\n"
        markdown_content += trend_summary
        
        if papers_data and papers_data.get("papers"):
            for i, paper in enumerate(papers_data["papers"], 1):
                # 简化摘要（取前 150 字）
                summary = paper.get("summary", "")
                if len(summary) > 150:
                    summary = summary[:150] + "..."
                
                markdown_content += f"**{i}. {paper['title']}**\n\n"
                markdown_content += f"📝 **作者**: {', '.join(paper['authors'])}  \n"
                markdown_content += f"📅 **日期**: {paper['published']}  \n"
                markdown_content += f"⭐ **相关性**: {paper['relevance_score']}分  \n"
                markdown_content += f"📖 **摘要**: {summary}\n\n"
                markdown_content += f"🔗 [查看论文]({paper['url']})\n\n"
                markdown_content += "---\n\n"
        else:
            markdown_content += "暂无热门 arXiv 论文。\n\n"
        return markdown_content
    except subprocess.TimeoutExpired:
        return "获取 arXiv 论文失败：请求超时（45 秒）\n\n"
    except json.JSONDecodeError as e:
        return f"获取 arXiv 论文失败：JSON 解析错误 {e}\n\n"
    except Exception as e:
        return f"获取 arXiv 论文失败：{e}\n\n"

def get_daily_brief():
    try:
        cmd = "python3 /root/workspace/skills/daily-brief/brief.py all"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=90)
        if result.returncode != 0:
            return f"获取每日简报失败：命令返回码 {result.returncode}\n\n"
        return result.stdout.strip() + "\n\n"
    except subprocess.TimeoutExpired:
        return "获取每日简报失败：请求超时（90 秒）\n\n"
    except Exception as e:
        return f"获取每日简报失败：{e}\n\n"

def send_to_feishu(title, content):
    try:
        # 飞书推送使用 feishu.py 脚本
        feishu_cmd = f"python3 /root/workspace/skills/feishu-push/feishu.py --title \"{title}\" \"{content}\""
        
        print(f"Executing Feishu command: {feishu_cmd}")
        feishu_result = subprocess.run(feishu_cmd, shell=True, capture_output=True, text=True, timeout=30)
        print(f"Feishu response: {feishu_result.stdout}")
        return feishu_result.stdout
    except subprocess.TimeoutExpired:
        return "发送飞书消息超时：请求超时（30 秒）"
    except subprocess.CalledProcessError as e:
        return f"发送飞书消息失败：{e.stderr}"
    except Exception as e:
        return f"发送飞书消息失败：{e}"

if __name__ == "__main__":
    today_date = datetime.date.today().strftime("%Y年%m月%d日")
    report_title = f"知微每日报告 - {today_date}"
    
    full_content = f"# {report_title}\n\n"
    
    full_content += get_daily_brief()
    full_content += "\n---\n\n"
    full_content += get_arxiv_papers()

    print("Generated Report Content:")
    print(full_content)

    feishu_response = send_to_feishu(report_title, full_content)
    print(f"Feishu API response: {feishu_response}")
