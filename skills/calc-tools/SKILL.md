---
name: calc-tools
description: 服务器硬件速算工具，功耗/带宽/容量/机柜规划
metadata: { "openclaw": { "emoji": "🔢" } }
---

# 硬件速算工具

当用户需要计算服务器功耗、内存带宽、存储容量、机柜规划等时使用此技能。

## 触发方式
- "算一下这个配置的功耗"
- "内存带宽多少"
- "RAID5 可用容量多少"
- "这个机柜能放多少台"

## 使用方法

### 功耗估算
python3 /root/workspace/skills/calc-tools/calc.py power \
  --cpu-tdp 360 --cpu-count 2 \
  --gpu-tdp 700 --gpu-count 8 \
  --dimm-count 32 --dimm-watt 12 \
  --disk-count 24 --disk-watt 10 \
  --fan-watt 100 --psu-efficiency 0.94
##内存带宽
python3 /root/workspace/skills/calc-tools/calc.py memory-bw \
  --channels 12 --frequency 4800 --width 8 --cpu-count 2
##存储容量（RAID）
python3 /root/workspace/skills/calc-tools/calc.py storage \
  --disk-size 3.84 --disk-count 24 --raid-level 5 --hot-spare 1 --usable-ratio 0.85
##机柜规划
python3 /root/workspace/skills/calc-tools/calc.py rack \
  --server-u 2 --server-watt 2500 --rack-u 42 --rack-kw 20 --pdu-redundancy 2
##网络带宽
python3 /root/workspace/skills/calc-tools/calc.py network \
  --port-speed 100 --port-count 32 --oversubscription 3
##列出所有计算器
python3 /root/workspace/skills/calc-tools/calc.py list
输出
计算结果包含数值和简要建议，直接展示给用户。
