#!/bin/bash
# Antigravity Tools - macOS 自启动检查脚本
# 检查 8045 端口是否可用，如不可用则启动服务

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_FILE="${SCRIPT_DIR}/antigravity-startup.log"
PORT=8045

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# 检查端口是否被占用
check_port() {
    lsof -i :${PORT} > /dev/null 2>&1
    return $?
}

# 检查 Docker 是否运行
check_docker() {
    docker info > /dev/null 2>&1
    return $?
}

# 启动 Antigravity Tools
start_service() {
    log "🚀 启动 Antigravity Tools..."
    
    if ! check_docker; then
        log "❌ Docker 未运行，请先启动 Docker Desktop"
        # 尝试启动 Docker Desktop
        open -a Docker
        sleep 30
        
        if ! check_docker; then
            log "❌ Docker 启动失败"
            return 1
        fi
    fi
    
    # 检查容器是否已存在
    if docker ps -a | grep -q antigravity-tools; then
        log "📦 发现现有容器，尝试重启..."
        docker start antigravity-tools 2>/dev/null || docker restart antigravity-tools
    else
        log "📦 创建新容器..."
        docker run -d \
            --name antigravity-tools \
            -p ${PORT}:${PORT} \
            --restart unless-stopped \
            antigravity-tools:latest
    fi
    
    # 等待服务启动
    log "⏳ 等待服务启动..."
    sleep 10
    
    if check_port; then
        log "✅ Antigravity Tools 启动成功，端口 ${PORT} 可用"
        return 0
    else
        log "❌ 服务启动失败，端口 ${PORT} 不可用"
        return 1
    fi
}

# 主流程
main() {
    log "=" 
    log "Antigravity Tools 自启动检查"
    log "="
    
    if check_port; then
        log "✅ 端口 ${PORT} 已被占用，服务可能已在运行"
        exit 0
    fi
    
    log "⚠️ 端口 ${PORT} 空闲，尝试启动服务..."
    
    if start_service; then
        log "✅ 自启动完成"
        exit 0
    else
        log "❌ 自启动失败"
        exit 1
    fi
}

main "$@"
