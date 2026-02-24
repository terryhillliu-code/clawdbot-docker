#!/bin/bash
set -e
cd ~/clawdbot-docker

echo "================================================"
echo "  ClawdBot Docker v4.3 部署"
echo "================================================"

docker rm -f clawdbot 2>/dev/null || true
docker compose down 2>/dev/null || true

mkdir -p data/openclaw/agents/main/agent data/clawdbot canvas workspace/skills skills

docker compose build --no-cache
docker compose up -d

sleep 25

echo ""
echo "--- 验证 ---"
docker inspect clawdbot --format='健康: {{.State.Health.Status}}'
docker logs clawdbot 2>&1 | grep "agent model" | tail -1
docker exec clawdbot sh -c '
echo "node=$(node --version) bun=$(bun --version) python=$(python3 --version 2>&1)"
openclaw skills list 2>/dev/null | grep "Skills"
'

echo ""
echo "================================================"
echo "  部署完成！"
echo "  WebUI: http://127.0.0.1:18789/?token=aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"
echo "  模型: claude-opus-4-6-thinking"
echo "================================================"
