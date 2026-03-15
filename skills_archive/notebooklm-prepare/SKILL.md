# NotebookLM Prepare Skill

## Description
该技能用于将已下载的微信公众号文章进行质量检查、筛选和归档打包，生成可直接上传到 Google NotebookLM 的文件批次。与 wechat-download 技能配合使用。

## Capabilities
- 列出所有已下载文章，显示日期、字数、标题
- 质量检查：Front Matter 完整性、内容长度、图片链接、残留噪音，给出 0-100 分评分
- 按日期范围和关键词筛选文章
- 归档打包为编号批次目录，含 manifest.json 和上传指南
- 20 篇以内额外生成合并文件
- 查看已有归档批次

## Workflow

### 列出文章
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --list
质量检查
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --check
创建归档
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --archive
按条件归档
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --archive --from 2024-01-01 --to 2024-12-31
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --archive --keyword "AI"
查看归档批次
python3 /root/workspace/skills/notebooklm-prepare/scripts/prepare.py --batches
输出
原始文章：/root/workspace/wechat_articles/raw/
归档输出：/root/workspace/wechat_articles/archive/batch_NNN/
Constraints
纯 Python，不需要浏览器
NotebookLM 单 Notebook 最多 50 个 Source
date 字段对时间线分析至关重要
