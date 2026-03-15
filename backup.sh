#!/bin/bash
# OpenClaw 备份脚本
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=~/openclaw-backups/$DATE

mkdir -p $BACKUP_DIR
cp -r ~/clawdbot-docker/data/openclaw $BACKUP_DIR/
cp -r ~/clawdbot-docker/data/clawdbot $BACKUP_DIR/
cp ~/clawdbot-docker/Dockerfile $BACKUP_DIR/
cp ~/clawdbot-docker/docker-compose.yml $BACKUP_DIR/

echo "✅ 备份完成: $BACKUP_DIR"
ls -la $BACKUP_DIR
