#!/usr/bin/env python3
"""AI 基础设施规划工具"""
import argparse, json, sys, math

GPU_SPECS = {
    "H200": {"vram_gb":141,"bw_tbs":4.8,"fp16":989,"tdp":700,"price":30000,"nvlink":True},
    "H100": {"vram_gb":80,"bw_tbs":3.35,"fp16":989,"tdp":700,"price":25000,"nvlink":True},
    "A100": {"vram_gb":80,"bw_tbs":2.0,"fp16":312,"tdp":400,"price":10000,"nvlink":True},
    "L40S": {"vram_gb":48,"bw_tbs":0.864,"fp16":362,"tdp":350,"price":7000,"nvlink":False},
    "RTX 4090": {"vram_gb":24,"bw_tbs":1.0,"fp16":330,"tdp":450,"price":1599,"nvlink":False},
    "MI300X": {"vram_gb":192,"bw_tbs":5.3,"fp16":1307,"tdp":750,"price":15000,"nvlink":False},
}

LLM_DB = {
    "GPT-4": {"params_b":1800,"context":128000,"license":"closed"},
    "Llama 3.1 405B": {"params_b":405,"context":131072,"license":"open"},
    "Llama 3.1 70B": {"params_b":70,"context":131072,"license":"open"},
    "Llama 3.1 8B": {"params_b":8,"context":131072,"license":"open"},
    "Qwen 2.5 72B": {"params_b":72,"context":131072,"license":"open"},
    "Qwen 2.5 7B": {"params_b":7,"context":131072,"license":"open"},
    "DeepSeek V3": {"params_b":671,"context":128000,"license":"open"},
    "Mixtral 8x22B": {"params_b":141,"context":65536,"license":"open"},
}

PREC = {"fp32":4,"fp16":2,"bf16":2,"fp8":1,"int8":1,"int4":0.5}

def vram(params_b, precision="fp16"):
    bpp = PREC.get(precision, 2)
    model_gb = params_b * bpp
    kv_gb = params_b * 0.1
    total = model_gb + kv_gb + 2
    opts = {}
    for g, s in GPU_SPECS.items():
        cards = max(1, math.ceil(total / s["vram_gb"]))
        opts[g] = {"cards": cards, "vram_per_card": s["vram_gb"], "util_pct": round(total/(cards*s["vram_gb"])*100,1)}
    return {"params_b":params_b,"precision":precision,"model_gb":round(model_gb,1),"kv_cache_gb":round(kv_gb,1),"total_vram_gb":round(total,1),"gpu_options":opts}

def inference(params_b, gpu_name, batch=1):
    g = GPU_SPECS.get(gpu_name)
    if not g: return {"error":"未知GPU: "+gpu_name}
    v = vram(params_b)
    cards = v["gpu_options"].get(gpu_name,{}).get("cards",1)
    bw = g["bw_tbs"]*1000
    model_bytes = params_b*2
    tps_single = bw/(model_bytes*1.1)
    tps_batch = tps_single*min(batch,8)*0.7
    return {"model_params_b":params_b,"gpu":gpu_name,"cards_needed":cards,"batch_size":batch,
            "tokens_per_sec":round(tps_batch,1),"first_token_ms":round(1000/tps_single*10,1),
            "gpu_cost_usd":cards*g["price"],"power_watts":cards*g["tdp"]}

def train(params_b, tokens_t, gpu_name):
    g = GPU_SPECS.get(gpu_name)
    if not g: return {"error":"未知GPU: "+gpu_name}
    flops = 6*params_b*1e9*tokens_t*1e12
    gpu_fps = g["fp16"]*1e12*0.4
    gpu_hours = flops/gpu_fps/3600
    cards = max(1, math.ceil(params_b*2/g["vram_gb"]))
    wall_hours = gpu_hours/cards
    rates = {"H100":3.5,"A100":2.0,"H200":4.5,"MI300X":2.8,"L40S":1.5,"RTX 4090":0.8}
    rate = rates.get(gpu_name, 2.0)
    return {"params_b":params_b,"tokens_t":tokens_t,"gpu":gpu_name,"gpu_hours":round(gpu_hours),
            "cards":cards,"wall_hours":round(wall_hours),"wall_days":round(wall_hours/24,1),
            "cloud_cost_usd":round(gpu_hours*rate),"rate_per_hour":rate,
            "hw_cost_usd":cards*g["price"],"power_kw":round(cards*g["tdp"]/1000,1)}

def cluster(params_b, gpu_name, purpose="inference"):
    g = GPU_SPECS.get(gpu_name)
    if not g: return {"error":"未知GPU: "+gpu_name}
    if purpose == "inference":
        v = vram(params_b)
        cards = v["gpu_options"].get(gpu_name,{}).get("cards",1)
        total = max(cards,2)*2
    else:
        cards = max(8, math.ceil(params_b*4/g["vram_gb"]))
        total = cards
    nodes = math.ceil(total/8)
    return {"purpose":purpose,"params_b":params_b,"gpu":gpu_name,"total_gpus":total,
            "nodes_8gpu":nodes,"total_vram_gb":total*g["vram_gb"],
            "power_kw":round(total*g["tdp"]/1000,1),"hw_cost_usd":total*g["price"],
            "cooling":"液冷" if g["tdp"]>=500 else "风冷",
            "network":str(nodes)+"节点 400Gbps InfiniBand" if nodes>1 else "单节点NVLink"}

def models():
    out = []
    for n, m in LLM_DB.items():
        e = {"name":n}; e.update(m)
        if m["params_b"]>0:
            e["fp16_vram_gb"]=round(m["params_b"]*2*1.1,1)
            e["int4_vram_gb"]=round(m["params_b"]*0.5*1.1,1)
        out.append(e)
    return {"models":out}

def recommend(params_b, budget, purpose="inference"):
    opts = []
    for gn, gs in GPU_SPECS.items():
        v = vram(params_b)
        cards = v["gpu_options"].get(gn,{}).get("cards",99)
        cost = cards*gs["price"]
        if cost <= budget:
            opts.append({"gpu":gn,"cards":cards,"cost":cost,
                        "perf":inference(params_b,gn,32) if purpose=="inference" else train(params_b,1,gn)})
    opts.sort(key=lambda x: x["cost"])
    return {"params_b":params_b,"budget":budget,"purpose":purpose,"options":opts,
            "recommendation":opts[0]["gpu"] if opts else "预算不足"}

def main():
    p = argparse.ArgumentParser(description="AI基础设施规划")
    s = p.add_subparsers(dest="cmd")
    s1 = s.add_parser("vram"); s1.add_argument("--params",type=float,required=True); s1.add_argument("--precision",default="fp16")
    s2 = s.add_parser("inference"); s2.add_argument("--params",type=float,required=True); s2.add_argument("--gpu",required=True); s2.add_argument("--batch",type=int,default=1)
    s3 = s.add_parser("train"); s3.add_argument("--params",type=float,required=True); s3.add_argument("--tokens",type=float,required=True); s3.add_argument("--gpu",required=True)
    s4 = s.add_parser("cluster"); s4.add_argument("--params",type=float,required=True); s4.add_argument("--gpu",required=True); s4.add_argument("--purpose",default="inference")
    s.add_parser("models")
    s5 = s.add_parser("recommend"); s5.add_argument("--params",type=float,required=True); s5.add_argument("--budget",type=float,required=True); s5.add_argument("--purpose",default="inference")
    a = p.parse_args()
    if not a.cmd: p.print_help(); sys.exit(1)
    if a.cmd=="vram": r=vram(a.params,a.precision)
    elif a.cmd=="inference": r=inference(a.params,a.gpu,a.batch)
    elif a.cmd=="train": r=train(a.params,a.tokens,a.gpu)
    elif a.cmd=="cluster": r=cluster(a.params,a.gpu,a.purpose)
    elif a.cmd=="models": r=models()
    elif a.cmd=="recommend": r=recommend(a.params,a.budget,a.purpose)
    print(json.dumps(r, ensure_ascii=False, indent=2))

if __name__=="__main__": main()
