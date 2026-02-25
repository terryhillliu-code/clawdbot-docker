#!/bin/bash
# OpenClaw 模型快捷切换脚本（同步到共享配置）

SHARED_CONFIG=~/logs/current_model.json

show_help() {
    echo "📋 模型切换 (ocmodel)"
    echo ""
    echo "用法: ocmodel <数字>"
    echo ""
    echo "【包月】"
    echo "  1 - Qwen 3.5 Plus（通用）"
    echo "  2 - Qwen Coder（编程）"
    echo "  3 - Qwen Max（最强）"
    echo "  4 - Kimi K2.5（长文）"
    echo "  5 - GLM-5（智谱）"
    echo "  6 - MiniMax M2.5"
    echo ""
    echo "【按量】"
    echo "  7 - Qwen Plus"
    echo "  8 - Qwen Max"
    echo ""
    echo "当前模型:"
    if [ -f "$SHARED_CONFIG" ]; then
        cat "$SHARED_CONFIG" | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  {d[\"model_key\"]}. {d[\"name\"]}')"
    fi
}

case "$1" in
    1) MODEL="bailian/qwen3.5-plus"; NAME="Qwen 3.5 Plus（通用）"; PROVIDER="coding-plan"; MODEL_ID="qwen3.5-plus" ;;
    2) MODEL="bailian/qwen3-coder-plus"; NAME="Qwen Coder（编程）"; PROVIDER="coding-plan"; MODEL_ID="qwen3-coder-plus" ;;
    3) MODEL="bailian/qwen3-max-2026-01-23"; NAME="Qwen Max（最强）"; PROVIDER="coding-plan"; MODEL_ID="qwen3-max-2026-01-23" ;;
    4) MODEL="bailian/kimi-k2.5"; NAME="Kimi K2.5（长文）"; PROVIDER="coding-plan"; MODEL_ID="kimi-k2.5" ;;
    5) MODEL="bailian/glm-5"; NAME="GLM-5（智谱）"; PROVIDER="coding-plan"; MODEL_ID="glm-5" ;;
    6) MODEL="bailian/MiniMax-M2.5"; NAME="MiniMax M2.5"; PROVIDER="coding-plan"; MODEL_ID="MiniMax-M2.5" ;;
    7) MODEL="dashscope/qwen-plus"; NAME="Qwen Plus（按量）"; PROVIDER="dashscope"; MODEL_ID="qwen-plus" ;;
    8) MODEL="dashscope/qwen-max"; NAME="Qwen Max（按量）"; PROVIDER="dashscope"; MODEL_ID="qwen-max" ;;
    *)
        show_help
        exit 0
        ;;
esac

# 修改 OpenClaw 配置
docker exec clawdbot sed -i "s|\"primary\": \"[^\"]*\"|\"primary\": \"$MODEL\"|" /root/.openclaw/openclaw.json

# 保存到共享配置
cat > "$SHARED_CONFIG" << CONF
{
  "model_key": "$1",
  "provider": "$PROVIDER",
  "model": "$MODEL_ID",
  "name": "$NAME",
  "updated_at": "$(date '+%Y-%m-%d %H:%M:%S')"
}
CONF

echo "✅ 已切换到: $NAME"
echo "   模型: $MODEL_ID"
echo "   (已同步到飞书)"
