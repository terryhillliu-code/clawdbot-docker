---
name: ai-infra
description: AI基础设施规划 - LLM部署/GPU集群/训练成本/推理性能估算
metadata: { "openclaw": { "emoji": "🧠" } }
---

# AI 基础设施规划

## 触发方式
- "部署 Llama 70B 需要几张卡"
- "训练一个 13B 模型要多少钱"
- "对比不同 GPU 跑 LLM 的性价比"

## 使用方法
python3 /root/workspace/skills/ai-infra/infra.py vram --params 70 --precision fp16
python3 /root/workspace/skills/ai-infra/infra.py inference --params 70 --gpu H100 --batch 32
python3 /root/workspace/skills/ai-infra/infra.py train --params 70 --tokens 2 --gpu H100
python3 /root/workspace/skills/ai-infra/infra.py cluster --params 70 --gpu H100 --purpose inference
python3 /root/workspace/skills/ai-infra/infra.py models
python3 /root/workspace/skills/ai-infra/infra.py recommend --params 70 --budget 100000 --purpose inference
