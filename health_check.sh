#!/bin/bash
# 健康检查脚本

STATUS=$(docker inspect clawdbot --format='{{.State.Status}}' 2>/dev/null)
HEALTH=$(docker inspect clawdbot --format='{{.State.Health.Status}}' 2>/dev/null)

if [ "$STATUS" != "running" ]; then
    echo "❌ 容器未运行: $STATUS"
    # 可以加飞书告警
    exit 1
fi

if [ "$HEALTH" = "unhealthy" ]; then
    echo "⚠️ 容器不健康"
    docker logs clawdbot --tail 5
    exit 1
fi

echo "✅ OpenClaw 正常运行"
