#!/bin/bash
set -e

cd "$(dirname "$0")"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)

echo "========================================="
echo "  OpenClaw 重构脚本"
echo "  时间: $TIMESTAMP"
echo "========================================="

# 1. 备份当前镜像
echo ""
echo "[1/5] 备份当前镜像..."
mkdir -p backups/$TIMESTAMP
docker save clawdbot-docker-clawdbot 2>/dev/null | gzip > backups/$TIMESTAMP/clawdbot-image-pre-rebuild.tar.gz || true
cp docker-compose.yml backups/$TIMESTAMP/
cp Dockerfile backups/$TIMESTAMP/
cp .env backups/$TIMESTAMP/ 2>/dev/null || true
cp entrypoint.sh backups/$TIMESTAMP/
cp patch.js backups/$TIMESTAMP/
tar czf backups/$TIMESTAMP/data.tgz data/ 2>/dev/null || true
tar czf backups/$TIMESTAMP/skills.tgz skills/ 2>/dev/null || true
echo "   备份完成: backups/$TIMESTAMP/"

# 2. 停止旧容器
echo ""
echo "[2/5] 停止旧容器..."
docker compose down
docker rm -f clawdbot 2>/dev/null || true

# 3. 构建新镜像
echo ""
echo "[3/5] 构建新镜像（可能需要 10-15 分钟）..."
docker compose build --no-cache

# 4. 启动新容器
echo ""
echo "[4/5] 启动新容器..."
docker compose up -d

# 5. 验证
echo ""
echo "[5/5] 等待 30 秒后验证..."
sleep 30

echo ""
echo "========================================="
echo "  验证结果"
echo "========================================="

# 容器状态
STATUS=$(docker inspect clawdbot --format '{{.State.Status}}' 2>/dev/null || echo "not found")
echo "  容器状态:  $STATUS"

# OpenClaw 版本
VERSION=$(docker exec clawdbot openclaw --version 2>/dev/null || echo "unknown")
echo "  OpenClaw:  $VERSION"

# 端口响应
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:18789/ 2>/dev/null || echo "000")
echo "  HTTP 响应: $HTTP_CODE"

# ChromaDB
CHROMA=$(docker exec clawdbot python3 -c "import chromadb; print(chromadb.__version__)" 2>/dev/null || echo "未安装")
echo "  ChromaDB:  $CHROMA"

# 嵌入模型
EMBED=$(docker exec clawdbot python3 -c "from sentence_transformers import SentenceTransformer; m=SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2'); print('OK - 多语言模型已加载')" 2>/dev/null || echo "加载失败")
echo "  嵌入模型:  $EMBED"

# LLM 连通性
LLM_CODE=$(docker exec clawdbot curl -s -o /dev/null -w "%{http_code}" http://host.docker.internal:8045/ 2>/dev/null || echo "000")
echo "  LLM 网关:  $LLM_CODE"

# 知识库目录
KB=$(docker exec clawdbot ls /root/knowledge-base/ 2>/dev/null && echo "已挂载" || echo "未挂载")
echo "  知识库目录: $KB"

echo ""
if [ "$STATUS" = "running" ] && [ "$HTTP_CODE" = "200" ]; then
    echo "  ✅ 重构成功！"
else
    echo "  ❌ 重构可能有问题，请检查日志："
    echo "     docker logs clawdbot --tail 30"
    echo ""
    echo "  回滚命令："
    echo "     docker compose down"
    echo "     gunzip -c backups/$TIMESTAMP/clawdbot-image-pre-rebuild.tar.gz | docker load"
    echo "     cp backups/$TIMESTAMP/docker-compose.yml ."
    echo "     cp backups/$TIMESTAMP/Dockerfile ."
    echo "     docker compose up -d"
fi

echo ""
echo "========================================="
