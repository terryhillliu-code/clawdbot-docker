#!/bin/bash
# OpenClaw 快速重建脚本
cd ~/clawdbot-docker

echo "停止容器..."
docker-compose down

echo "重建镜像..."
docker-compose build --no-cache

echo "启动..."
docker-compose up -d

echo "等待启动..."
sleep 10

echo "状态:"
docker ps | grep clawdbot
docker logs clawdbot --tail 10
