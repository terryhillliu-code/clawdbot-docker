---
name: spec-compare
description: 硬件规格对比，生成对比表和差异分析
metadata: { "openclaw": { "emoji": "⚖️" } }
---

# 硬件规格对比

当用户需要对比 CPU、GPU、服务器、内存、网卡等硬件规格时使用此技能。

## 触发方式
- "对比 EPYC 9654 和 Xeon 8490H"
- "帮我做个GPU选型对比"
- "这两款服务器哪个好"

## 工作流程
1. 用户提供要对比的产品型号
2. AI 从已知信息或用户提供的 datasheet 中提取规格参数
3. AI 将规格组织为 YAML，写入临时文件
4. 调用脚本生成对比表

## 使用方法

### 生成对比（AI 先写好 YAML 数据文件再调用）
python3 /root/workspace/skills/spec-compare/speccompare.py compare --data /tmp/spec_data.yaml
##保存规格到规格库（积累复用）
python3 /root/workspace/skills/spec-compare/speccompare.py save --data /tmp/spec_data.yaml
##查看已保存的规格
python3 /root/workspace/skills/spec-compare/speccompare.py library
##从规格库对比
python3 /root/workspace/skills/spec-compare/speccompare.py compare-saved --names "EPYC-9654,Xeon-8490H"
##YAML 数据格式示例
category: CPU
items:
  - name: "AMD EPYC 9654"
    specs:
      核心数: 96
      线程数: 192
      基础频率: "2.4 GHz"
      最大频率: "3.7 GHz"
      L3缓存: "384 MB"
      TDP: "360W"
      内存通道: 12
      PCIe: "Gen5 x128"
      制程: "5nm"
      价格: "$11,805"
  - name: "Intel Xeon 8490H"
    specs:
      核心数: 60
      线程数: 120
      基础频率: "1.9 GHz"
      最大频率: "3.5 GHz"
      L3缓存: "112.5 MB"
      TDP: "350W"
      内存通道: 8
      PCIe: "Gen5 x80"
      制程: "Intel 7"
      价格: "$17,000"
