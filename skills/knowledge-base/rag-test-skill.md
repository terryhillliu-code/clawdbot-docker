---
name: rag-test
description: 测试 RAG 知识库挂载和文件可读性
metadata: { "openclaw": { "emoji": "🧪" } }
---

# RAG 知识库测试 Skill

用于验证宿主机 `~/KnowledgeBase` 目录是否正确挂载到 OpenClaw 容器，以及文件可读性。

## 触发方式
- "测试知识库挂载"
- "检查 RAG 配置"
- "验证 KnowledgeBase"

## 使用方法

```bash
# 运行测试
python3 /root/workspace/skills/knowledge-base/rag-test.py

# 或手动执行
python3 /root/workspace/skills/knowledge-base/rag.py test
```

## 测试项

1. ✅ 目录挂载验证
2. ✅ 文件可读性测试
3. ✅ RAG 数据库连接
4. ✅ 嵌入模型加载
5. ✅ 中文检索测试

## 输出

返回 JSON 格式测试结果，包含所有测试项的通过/失败状态。
