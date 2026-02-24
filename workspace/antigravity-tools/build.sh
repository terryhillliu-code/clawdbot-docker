#!/bin/bash
# Antigravity Tools - Build Script with Auto-Retry Mechanism
# 自动重试机制：针对网络不稳导致的构建失败

set -e

# 配置
IMAGE_NAME="antigravity-tools"
IMAGE_TAG="latest"
MAX_RETRIES=3
RETRY_DELAY=5

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 重试函数
retry_command() {
    local cmd="$1"
    local description="$2"
    local retries=0
    
    log_info "开始执行：$description"
    
    while [ $retries -lt $MAX_RETRIES ]; do
        if eval "$cmd"; then
            log_info "✅ $description 成功"
            return 0
        else
            retries=$((retries + 1))
            if [ $retries -lt $MAX_RETRIES ]; then
                log_warn "⚠️ $description 失败 (尝试 $retries/$MAX_RETRIES)，${RETRY_DELAY}秒后重试..."
                sleep $RETRY_DELAY
                RETRY_DELAY=$((RETRY_DELAY * 2))  # 指数退避
            else
                log_error "❌ $description 失败，已达最大重试次数 ($MAX_RETRIES)"
                return 1
            fi
        fi
    done
}

# 清理旧镜像（可选）
cleanup_old_images() {
    log_info "清理旧的构建缓存..."
    docker builder prune -f --filter "until=24h" 2>/dev/null || true
}

# 构建前检查
pre_build_check() {
    log_info "执行构建前检查..."
    
    # 检查 Docker 是否运行
    if ! docker info > /dev/null 2>&1; then
        log_error "Docker 未运行，请先启动 Docker"
        exit 1
    fi
    
    # 检查网络连接
    if ! curl -s --connect-timeout 5 https://pypi.org > /dev/null; then
        log_warn "⚠️ 网络连接可能不稳定，构建可能会失败"
    fi
    
    # 检查磁盘空间
    local available_space=$(df -m / | awk 'NR==2 {print $4}')
    if [ "$available_space" -lt 5000 ]; then
        log_warn "⚠️ 磁盘空间不足 (${available_space}MB)，建议至少 5GB"
    fi
    
    log_info "✅ 构建前检查完成"
}

# 主构建流程
main() {
    log_info "🚀 开始构建 Antigravity Tools 镜像..."
    log_info "镜像名称：${IMAGE_NAME}:${IMAGE_TAG}"
    
    # 清理
    cleanup_old_images
    
    # 构建前检查
    pre_build_check
    
    # Docker Build（带重试）
    retry_command \
        "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} ." \
        "Docker 镜像构建"
    
    # 验证镜像
    log_info "验证构建的镜像..."
    if docker images | grep -q "${IMAGE_NAME}.*${IMAGE_TAG}"; then
        log_info "✅ 镜像构建成功!"
        docker images | grep "${IMAGE_NAME}"
    else
        log_error "❌ 镜像验证失败"
        exit 1
    fi
    
    # 显示镜像大小
    local image_size=$(docker images ${IMAGE_NAME}:${IMAGE_TAG} --format "{{.Size}}")
    log_info "镜像大小：${image_size}"
    
    log_info "🎉 构建完成！"
    log_info "运行容器：docker run -d -p 8045:8045 --name antigravity-tools ${IMAGE_NAME}:${IMAGE_TAG}"
}

# 执行
main "$@"
