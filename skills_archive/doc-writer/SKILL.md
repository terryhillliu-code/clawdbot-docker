---
name: doc-writer
description: 生成架构设计、选型报告、BOM清单等技术文档，支持多种模板
metadata: { "openclaw": { "emoji": "📄" } }
---

# 架构文档生成

当用户需要编写架构文档、选型报告、BOM清单、技术评审材料时使用此技能。

## 触发方式
- "帮我写一个xxx的架构设计文档"
- "生成选型报告"
- "做一个BOM清单"
- "写技术评审材料"

## 使用方法

### 查看可用模板
python3 /root/workspace/skills/doc-writer/docwriter.py templates
##用模板生成文档（AI填充 YAML 后调用）
python3 /root/workspace/skills/doc-writer/docwriter.py generate \
  --template architecture \
  --data /tmp/doc_data.yaml \
  --output /root/downloads/documents/
##快速生成（直接传参数）
python3 /root/workspace/skills/doc-writer/docwriter.py quick \
  --template architecture \
  --title "XX项目服务器架构设计" \
  --author "刘芳" \
  --output /root/downloads/documents/
##工作流程
用户描述需求
AI 根据模板字段列表，与用户确认关键信息
AI 将信息组织为 YAML 格式，写入临时文件
调用 generate 命令渲染为 Markdown 文档
用户可继续要求修改补充
可用模板
architecture: 架构设计文档
selection: 选型报告
bom: BOM 物料清单
review: 技术评审材料
capacity: 容量规划文档
weekly: 项目周报
自定义模板
将 .md.j2 模板文件放到 /root/downloads/doc-templates/ 目录即可扩展。
