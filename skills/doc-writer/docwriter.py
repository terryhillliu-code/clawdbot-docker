#!/usr/bin/env python3
"""架构文档生成器"""

import argparse
import os
import re
import yaml
from datetime import datetime
from pathlib import Path
from string import Template

BUILTIN_TEMPLATES_DIR = Path(__file__).parent / "templates"
CUSTOM_TEMPLATES_DIR = Path("/root/downloads/doc-templates")
OUTPUT_DIR = Path("/root/downloads/documents")

# ============================================================
# 内置模板定义（用 Python string.Template，$变量名）
# ============================================================
BUILTIN_TEMPLATES = {

"architecture": {
    "name": "架构设计文档",
    "fields": ["title", "author", "date", "version", "background",
               "requirements", "architecture", "components",
               "deployment", "risks", "timeline"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 文档版本 | $version |
| 作者 | $author |
| 日期 | $date |
| 状态 | 草稿 |

---

## 1. 背景与目标

$background

## 2. 需求分析

$requirements

## 3. 架构设计

$architecture

## 4. 核心组件

$components

## 5. 部署方案

$deployment

## 6. 风险与应对

$risks

## 7. 里程碑与计划

$timeline

---

> 本文档由 doc-writer 生成于 $date
"""
},

"selection": {
    "name": "选型报告",
    "fields": ["title", "author", "date", "scenario", "requirements",
               "candidates", "comparison", "testing", "conclusion", "recommendation"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 作者 | $author |
| 日期 | $date |

---

## 1. 选型场景

$scenario

## 2. 选型要求

$requirements

## 3. 候选方案

$candidates

## 4. 对比分析

$comparison

## 5. 测试验证

$testing

## 6. 结论

$conclusion

## 7. 推荐方案

$recommendation

---

> 本文档由 doc-writer 生成于 $date
"""
},

"bom": {
    "name": "BOM 物料清单",
    "fields": ["title", "project", "author", "date", "items", "summary"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 项目名称 | $project |
| 作者 | $author |
| 日期 | $date |

---

## 物料清单

| 序号 | 类别 | 型号/规格 | 数量 | 单价 | 总价 | 供应商 | 备注 |
|------|------|----------|------|------|------|--------|------|
$items

## 汇总

$summary

---

> 本文档由 doc-writer 生成于 $date
"""
},

"review": {
    "name": "技术评审材料",
    "fields": ["title", "author", "date", "reviewers",
               "overview", "design", "questions", "decisions", "actions"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 作者 | $author |
| 日期 | $date |
| 评审人 | $reviewers |

---

## 1. 方案概述

$overview

## 2. 技术设计要点

$design

## 3. 待讨论问题

$questions

## 4. 评审决策

$decisions

## 5. 后续行动项

$actions

---

> 本文档由 doc-writer 生成于 $date
"""
},

"capacity": {
    "name": "容量规划文档",
    "fields": ["title", "author", "date", "current_state",
               "growth", "compute", "storage", "network", "plan"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 作者 | $author |
| 日期 | $date |

---

## 1. 当前资源现状

$current_state

## 2. 业务增长预测

$growth

## 3. 计算资源规划

$compute

## 4. 存储资源规划

$storage

## 5. 网络资源规划

$network

## 6. 采购/扩容计划

$plan

---

> 本文档由 doc-writer 生成于 $date
"""
},

"weekly": {
    "name": "项目周报",
    "fields": ["title", "author", "date", "week_range",
               "completed", "in_progress", "issues", "next_week"],
    "content": """# $title

| 项目 | 内容 |
|------|------|
| 作者 | $author |
| 周期 | $week_range |
| 日期 | $date |

---

## 本周完成

$completed

## 进行中

$in_progress

## 问题与风险

$issues

## 下周计划

$next_week

---

> 本文档由 doc-writer 生成于 $date
"""
},
}


def list_templates():
    """列出所有可用模板"""
    print("📄 可用文档模板:\n")
    print("  内置模板:")
    for key, tmpl in BUILTIN_TEMPLATES.items():
        fields = ", ".join(tmpl["fields"][:5])
        print(f"    {key:15s}  {tmpl['name']}")
        print(f"    {'':15s}  字段: {fields}...")
        print()

    # 自定义模板
    if CUSTOM_TEMPLATES_DIR.exists():
        custom = list(CUSTOM_TEMPLATES_DIR.glob("*.md")) + list(CUSTOM_TEMPLATES_DIR.glob("*.md.j2"))
        if custom:
            print("  自定义模板:")
            for f in custom:
                print(f"    {f.stem}")


def generate(template_name, data_file, output_dir=None):
    """从YAML数据生成文档"""
    if template_name not in BUILTIN_TEMPLATES:
        print(f"❌ 未知模板: {template_name}")
        list_templates()
        return

    tmpl = BUILTIN_TEMPLATES[template_name]

    # 读取数据
    try:
        with open(data_file, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except Exception as e:
        print(f"❌ 读取数据文件失败: {e}")
        return

    # 填充默认值
    data.setdefault("date", datetime.now().strftime("%Y-%m-%d"))
    data.setdefault("author", "")
    data.setdefault("version", "v1.0")
    for field in tmpl["fields"]:
        data.setdefault(field, f"（待补充: {field}）")

    # 渲染
    try:
        content = Template(tmpl["content"]).safe_substitute(data)
    except Exception as e:
        print(f"❌ 渲染失败: {e}")
        return

    # 输出
    out_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_title = re.sub(r'[^\w\u4e00-\u9fff-]', '_', data.get("title", template_name))[:60]
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"{date_str}_{safe_title}.md"
    filepath = out_dir / filename

    filepath.write_text(content, encoding="utf-8")
    print(f"✅ 文档已生成: {filepath}")
    print(f"   模板: {tmpl['name']}")
    print(f"   字数: {len(content)}")


def quick_generate(template_name, title, author="", output_dir=None):
    """快速生成（只填标题和作者，其余待补充）"""
    if template_name not in BUILTIN_TEMPLATES:
        print(f"❌ 未知模板: {template_name}")
        return

    tmpl = BUILTIN_TEMPLATES[template_name]

    data = {
        "title": title,
        "author": author,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "version": "v1.0",
    }
    for field in tmpl["fields"]:
        data.setdefault(field, f"（待补充）")

    content = Template(tmpl["content"]).safe_substitute(data)

    out_dir = Path(output_dir) if output_dir else OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_title = re.sub(r'[^\w\u4e00-\u9fff-]', '_', title)[:60]
    date_str = datetime.now().strftime("%Y%m%d")
    filename = f"{date_str}_{safe_title}.md"
    filepath = out_dir / filename

    filepath.write_text(content, encoding="utf-8")
    print(f"✅ 文档框架已生成: {filepath}")
    print(f"   模板: {tmpl['name']}")
    print(f"   💡 请补充标记为「待补充」的章节")


def show_fields(template_name):
    """显示模板所需字段（供AI参考）"""
    if template_name not in BUILTIN_TEMPLATES:
        print(f"❌ 未知模板: {template_name}")
        return

    tmpl = BUILTIN_TEMPLATES[template_name]
    print(f"📋 模板「{tmpl['name']}」所需字段:\n")
    print("```yaml")
    for field in tmpl["fields"]:
        print(f'{field}: ""')
    print("```")
    print(f"\n将以上 YAML 填充后保存为文件，传给 generate 命令即可。")


def main():
    parser = argparse.ArgumentParser(description="架构文档生成器")
    sub = parser.add_subparsers(dest="action")

    sub.add_parser("templates", help="列出模板")

    p_gen = sub.add_parser("generate", help="从YAML生成")
    p_gen.add_argument("--template", required=True)
    p_gen.add_argument("--data", required=True, help="YAML数据文件")
    p_gen.add_argument("--output", default=None)

    p_quick = sub.add_parser("quick", help="快速生成框架")
    p_quick.add_argument("--template", required=True)
    p_quick.add_argument("--title", required=True)
    p_quick.add_argument("--author", default="")
    p_quick.add_argument("--output", default=None)

    p_fields = sub.add_parser("fields", help="查看模板字段")
    p_fields.add_argument("--template", required=True)

    args = parser.parse_args()

    if args.action == "templates":
        list_templates()
    elif args.action == "generate":
        generate(args.template, args.data, args.output)
    elif args.action == "quick":
        quick_generate(args.template, args.title, args.author, args.output)
    elif args.action == "fields":
        show_fields(args.template)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
