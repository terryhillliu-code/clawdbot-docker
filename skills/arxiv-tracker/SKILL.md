---
name: arxiv-tracker
description: arXiv论文追踪v2 - 搜索/每日精选/自动下载/相关性评分
metadata: { "openclaw": { "emoji": "📄" } }
---

# arXiv 论文追踪 v2

搜索、追踪、下载 arXiv 论文。自动识别与 AI/硬件架构相关的论文并评分。

## 触发方式
- "今天有什么值得看的 AI 论文"
- "下载最近的 LLM 推理优化论文"
- "搜索 transformer 架构论文"
- "帮我追踪每天的重要论文"

## 使用方法

### 搜索论文（按相关性排序）
python3 /root/workspace/skills/arxiv-tracker/arxiv.py search --query "LLM inference optimization" --limit 10

### 分类最新论文
python3 /root/workspace/skills/arxiv-tracker/arxiv.py latest --category cs.AI --limit 10
python3 /root/workspace/skills/arxiv-tracker/arxiv.py latest --category cs.AR --limit 10

### 每日精选（自动筛选高相关性论文）
python3 /root/workspace/skills/arxiv-tracker/arxiv.py daily --categories "cs.AI,cs.LG,cs.AR" --min-score 2 --limit 20

### 下载单篇论文
python3 /root/workspace/skills/arxiv-tracker/arxiv.py download --id "2401.12345"
python3 /root/workspace/skills/arxiv-tracker/arxiv.py download --id "https://arxiv.org/abs/2401.12345"

### 下载每日精选（自动下载+生成摘要）
python3 /root/workspace/skills/arxiv-tracker/arxiv.py download-daily --categories "cs.AI,cs.LG" --min-score 2 --max 10

### 批量下载
python3 /root/workspace/skills/arxiv-tracker/arxiv.py download-batch --ids "2401.12345,2401.67890"

### 列出已下载论文
python3 /root/workspace/skills/arxiv-tracker/arxiv.py list

### 查看分类
python3 /root/workspace/skills/arxiv-tracker/arxiv.py categories

## 常用分类
  cs.AI  人工智能           cs.AR  计算机架构
  cs.LG  机器学习           cs.CL  NLP/计算语言学
  cs.CV  计算机视觉         cs.DC  分布式计算

## 相关性关键词
LLM, transformer, inference, quantization, GPU, accelerator, distributed,
parallel, memory, bandwidth, training, optimization, architecture, MoE, etc.

## 输出
- 论文列表带相关性评分和匹配的关键词
- 下载到 ~/arxiv_papers/ 目录，按日期分组
- 每日精选会生成 README.txt 摘要文件

## 建议用法
每天执行一次 download-daily 自动收集重要论文：
python3 /root/workspace/skills/arxiv-tracker/arxiv.py download-daily --max 10
