#!/usr/bin/env python3
"""硬件基准查询工具"""
import argparse, json, sys

GPU_DB = {
    "H200": {"name":"NVIDIA H200 SXM","arch":"Hopper","process":"4nm","vram":"141GB HBM3e","bandwidth":"4.8 TB/s","fp16_tflops":989,"fp8_tflops":1979,"tdp_watts":700,"interconnect":"NVLink 4.0","launch":"2024-Q1","msrp_usd":30000,"use_case":"AI训练/推理旗舰"},
    "H100": {"name":"NVIDIA H100 SXM","arch":"Hopper","process":"4nm","vram":"80GB HBM3","bandwidth":"3.35 TB/s","fp16_tflops":989,"fp8_tflops":1979,"tdp_watts":700,"interconnect":"NVLink 4.0","launch":"2023-Q1","msrp_usd":25000,"use_case":"AI训练/推理"},
    "A100": {"name":"NVIDIA A100 SXM","arch":"Ampere","process":"7nm","vram":"80GB HBM2e","bandwidth":"2.0 TB/s","fp16_tflops":312,"fp8_tflops":0,"tdp_watts":400,"interconnect":"NVLink 3.0","launch":"2020-Q2","msrp_usd":10000,"use_case":"AI训练/推理"},
    "L40S": {"name":"NVIDIA L40S","arch":"Ada Lovelace","process":"4nm","vram":"48GB GDDR6","bandwidth":"864 GB/s","fp16_tflops":362,"fp8_tflops":724,"tdp_watts":350,"interconnect":"N/A","launch":"2023-Q3","msrp_usd":7000,"use_case":"AI推理/视觉"},
    "RTX 4090": {"name":"NVIDIA RTX 4090","arch":"Ada Lovelace","process":"4nm","vram":"24GB GDDR6X","bandwidth":"1.0 TB/s","fp16_tflops":330,"fp8_tflops":660,"tdp_watts":450,"interconnect":"NVLink桥接","launch":"2022-Q4","msrp_usd":1599,"use_case":"游戏/AI推理"},
    "MI300X": {"name":"AMD MI300X","arch":"CDNA 3","process":"5nm","vram":"192GB HBM3","bandwidth":"5.3 TB/s","fp16_tflops":1307,"fp8_tflops":2614,"tdp_watts":750,"interconnect":"Infinity Fabric","launch":"2023-Q4","msrp_usd":15000,"use_case":"AI训练/推理"},
    "Gaudi 3": {"name":"Intel Gaudi 3","arch":"Gaudi","process":"5nm","vram":"128GB HBM2e","bandwidth":"3.7 TB/s","fp16_tflops":1835,"fp8_tflops":1835,"tdp_watts":900,"interconnect":"RoCE v2","launch":"2024-Q2","msrp_usd":12000,"use_case":"AI训练"},
}

CPU_DB = {
    "EPYC 9654": {"name":"AMD EPYC 9654","arch":"Zen 4","cores":96,"threads":192,"boost_ghz":3.7,"tdp_watts":360,"memory":"DDR5-4800 12ch","pcie_lanes":128,"launch":"2022-Q4","msrp_usd":11805,"geekbench_multi":28000},
    "EPYC 9754": {"name":"AMD EPYC 9754 Bergamo","arch":"Zen 4c","cores":128,"threads":256,"boost_ghz":3.1,"tdp_watts":360,"memory":"DDR5-4800 12ch","pcie_lanes":128,"launch":"2023-Q3","msrp_usd":12900,"geekbench_multi":32000},
    "Xeon w9-3595X": {"name":"Intel Xeon w9-3595X","arch":"Granite Rapids","cores":60,"threads":120,"boost_ghz":4.8,"tdp_watts":385,"memory":"DDR5-6400 8ch","pcie_lanes":112,"launch":"2025-Q1","msrp_usd":7553,"geekbench_multi":25000},
    "Apple M4 Ultra": {"name":"Apple M4 Ultra","arch":"ARMv9","cores":32,"threads":32,"boost_ghz":4.4,"tdp_watts":150,"memory":"统一内存 512GB","pcie_lanes":0,"launch":"2025-Q1","msrp_usd":0,"geekbench_multi":38000},
}

def search(db, name):
    n = name.upper()
    return [v for k,v in db.items() if n in k.upper() or n in v["name"].upper()]

def compare_gpus(names):
    results = []
    for name in names.split(","):
        found = search(GPU_DB, name.strip())
        results.append(found[0] if found else {"name": name.strip(), "error": "未找到"})
    return {"compare": results, "count": len(results)}

def gpu_rank(top=10):
    ranked = sorted(GPU_DB.values(), key=lambda x: x.get("fp16_tflops",0), reverse=True)
    return {"ranking_by": "fp16_tflops", "gpus": ranked[:top]}

def cpu_rank(top=10):
    ranked = sorted(CPU_DB.values(), key=lambda x: x.get("geekbench_multi",0), reverse=True)
    return {"ranking_by": "geekbench_multi", "cpus": ranked[:top]}

def ai_cards():
    cards = []
    for gpu in GPU_DB.values():
        cards.append({
            "name": gpu["name"], "vram": gpu["vram"],
            "fp16": str(gpu["fp16_tflops"])+" TFLOPS",
            "bandwidth": gpu["bandwidth"],
            "tdp": str(gpu["tdp_watts"])+"W",
            "price": "$"+str(gpu["msrp_usd"]) if gpu["msrp_usd"] else "N/A",
            "perf_per_watt": round(gpu["fp16_tflops"]/gpu["tdp_watts"], 2),
        })
    cards.sort(key=lambda x: x["perf_per_watt"], reverse=True)
    return {"ai_accelerators": cards}

def main():
    p = argparse.ArgumentParser(description="硬件基准查询")
    s = p.add_subparsers(dest="cmd")
    s.add_parser("gpu").add_argument("--name", required=True)
    s.add_parser("cpu").add_argument("--name", required=True)
    s.add_parser("compare").add_argument("--gpus", required=True)
    s.add_parser("gpu-rank").add_argument("--top", type=int, default=10)
    s.add_parser("cpu-rank").add_argument("--top", type=int, default=10)
    s.add_parser("ai-cards")
    a = p.parse_args()
    if not a.cmd: p.print_help(); sys.exit(1)
    if a.cmd == "gpu": r = search(GPU_DB, a.name); r = r[0] if r else {"error":"未找到"}
    elif a.cmd == "cpu": r = search(CPU_DB, a.name); r = r[0] if r else {"error":"未找到"}
    elif a.cmd == "compare": r = compare_gpus(a.gpus)
    elif a.cmd == "gpu-rank": r = gpu_rank(a.top)
    elif a.cmd == "cpu-rank": r = cpu_rank(a.top)
    elif a.cmd == "ai-cards": r = ai_cards()
    print(json.dumps(r, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
