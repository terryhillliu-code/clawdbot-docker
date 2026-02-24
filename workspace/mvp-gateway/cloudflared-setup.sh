#!/bin/bash
# Cloudflare Tunnel 安装和配置脚本
# 自动化部署 OpenClaw 双向通道

set -e

# ============ 配置 ============
TUNNEL_NAME="openclaw-gateway"
DOMAIN="${CLOUDFLARE_DOMAIN:-your-domain.com}"
HOSTNAME="openclaw.${DOMAIN}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CREDS_FILE="${PROJECT_DIR}/credentials.json"
CONFIG_FILE="${PROJECT_DIR}/cloudflared-config.yml"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[!]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# ============ 检查依赖 ============
check_dependencies() {
    log_info "检查依赖..."
    
    # 检查 Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装"
        exit 1
    fi
    log_success "Docker 已安装"
    
    # 检查 docker-compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "docker-compose 未安装"
        exit 1
    fi
    log_success "docker-compose 已安装"
    
    # 检查 cloudflared CLI（可选，用于初始化）
    if command -v cloudflared &> /dev/null; then
        log_success "cloudflared CLI 已安装"
        HAS_CLOUDFLARED=true
    else
        log_warn "cloudflared CLI 未安装，部分功能需手动配置"
        HAS_CLOUDFLARED=false
    fi
}

# ============ 安装 cloudflared CLI ============
install_cloudflared() {
    if [ "$HAS_CLOUDFLARED" = true ]; then
        return
    fi
    
    log_info "安装 cloudflared CLI..."
    
    case "$(uname -s)" in
        Darwin)
            if command -v brew &> /dev/null; then
                brew install cloudflared
                log_success "cloudflared 已通过 Homebrew 安装"
            else
                log_error "请先安装 Homebrew: /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
                exit 1
            fi
            ;;
        Linux)
            # Debian/Ubuntu
            if command -v apt &> /dev/null; then
                curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
                sudo dpkg -i cloudflared.deb
                rm cloudflared.deb
                log_success "cloudflared 已通过 apt 安装"
            # RHEL/CentOS
            elif command -v yum &> /dev/null; then
                curl -L --output cloudflared.rpm https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.rpm
                sudo rpm -i cloudflared.rpm
                rm cloudflared.rpm
                log_success "cloudflared 已通过 yum 安装"
            else
                log_error "不支持的 Linux 发行版，请手动安装"
                exit 1
            fi
            ;;
        *)
            log_error "不支持的操作系统：$(uname -s)"
            exit 1
            ;;
    esac
}

# ============ 登录 Cloudflare ============
cloudflared_login() {
    log_info "登录 Cloudflare Zero Trust..."
    echo ""
    echo "请在浏览器中打开以下链接进行授权："
    echo "https://dash.teams.cloudflare.com/tunnies"
    echo ""
    
    cloudflared tunnel login
    
    log_success "登录成功"
}

# ============ 创建隧道 ============
create_tunnel() {
    log_info "创建隧道：$TUNNEL_NAME..."
    
    # 检查是否已存在
    if cloudflared tunnel list 2>/dev/null | grep -q "$TUNNEL_NAME"; then
        log_warn "隧道已存在，删除重建..."
        cloudflared tunnel delete "$TUNNEL_NAME"
    fi
    
    # 创建新隧道
    cloudflared tunnel create "$TUNNEL_NAME"
    
    # 复制凭证文件
    CLOUDFLARED_DIR="$HOME/.cloudflared"
    TUNNEL_ID=$(cloudflared tunnel list | grep "$TUNNEL_NAME" | awk '{print $1}')
    
    if [ -f "${CLOUDFLARED_DIR}/${TUNNEL_ID}.json" ]; then
        cp "${CLOUDFLARED_DIR}/${TUNNEL_ID}.json" "$CREDS_FILE"
        log_success "凭证文件已保存到：$CREDS_FILE"
    else
        log_error "未找到凭证文件"
        exit 1
    fi
}

# ============ 配置 DNS 路由 ============
configure_dns() {
    log_info "配置 DNS 路由..."
    
    # 添加 DNS 路由
    cloudflared tunnel route dns "$TUNNEL_NAME" "$HOSTNAME"
    
    log_success "DNS 路由已配置：$HOSTNAME"
}

# ============ 更新配置文件 ============
update_config() {
    log_info "更新配置文件..."
    
    # 替换域名
    if [ -f "$CONFIG_FILE" ]; then
        sed -i.bak "s/your-domain.com/${DOMAIN}/g" "$CONFIG_FILE"
        rm -f "${CONFIG_FILE}.bak"
        log_success "配置文件已更新：$CONFIG_FILE"
    else
        log_error "配置文件不存在：$CONFIG_FILE"
    fi
}

# ============ 提取 Token ============
extract_token() {
    log_info "提取 Tunnel Token..."
    
    if [ -f "$CREDS_FILE" ]; then
        # 从凭证文件提取 token
        TOKEN=$(grep -o '"tunnel_secret":"[^"]*"' "$CREDS_FILE" | cut -d'"' -f4)
        
        # 保存到 .env 文件
        cat > "${PROJECT_DIR}/.env" << EOF
# Cloudflare Tunnel 配置
CLOUDFLARE_TUNNEL_NAME=${TUNNEL_NAME}
CLOUDFLARE_TUNNEL_TOKEN=${TOKEN}
CLOUDFLARE_DOMAIN=${DOMAIN}
CLOUDFLARE_HOSTNAME=${HOSTNAME}

# Webhook 端点
WECOM_WEBHOOK_URL=https://${HOSTNAME}/wecom/receive
DINGTALK_WEBHOOK_URL=https://${HOSTNAME}/dingtalk/receive
EOF
        
        log_success "环境变量已保存到：${PROJECT_DIR}/.env"
    else
        log_error "凭证文件不存在"
    fi
}

# ============ 启动隧道 ============
start_tunnel() {
    log_info "启动 Cloudflare Tunnel..."
    
    cd "$PROJECT_DIR"
    
    # 加载环境变量
    if [ -f ".env" ]; then
        export $(cat .env | grep -v '^#' | xargs)
    fi
    
    # 使用 docker-compose 启动
    if docker-compose -f docker-compose.cloudflared.yml ps 2>/dev/null | grep -q "Up"; then
        log_warn "Tunnel 已在运行"
        docker-compose -f docker-compose.cloudflared.yml restart
    else
        docker-compose -f docker-compose.cloudflared.yml up -d
    fi
    
    # 等待启动
    sleep 5
    
    # 检查状态
    if docker-compose -f docker-compose.cloudflared.yml ps 2>/dev/null | grep -q "Up"; then
        log_success "Cloudflare Tunnel 已启动"
    else
        log_error "Tunnel 启动失败，查看日志：docker logs openclaw-cloudflared"
        exit 1
    fi
}

# ============ 验证连接 ============
verify_connection() {
    log_info "验证隧道连接..."
    
    # 等待隧道就绪
    for i in {1..10}; do
        if docker logs openclaw-cloudflared 2>&1 | grep -q "Route updated"; then
            log_success "隧道连接成功"
            return 0
        fi
        sleep 2
    done
    
    log_error "隧道连接超时"
    return 1
}

# ============ 显示状态 ============
show_status() {
    echo ""
    echo "========================================"
    echo "  Cloudflare Tunnel 状态"
    echo "========================================"
    echo ""
    
    # 容器状态
    echo "容器状态:"
    docker-compose -f docker-compose.cloudflared.yml ps
    echo ""
    
    # 隧道信息
    echo "隧道信息:"
    cloudflared tunnel list 2>/dev/null || echo "无法获取隧道信息"
    echo ""
    
    # Webhook 端点
    echo "Webhook 端点:"
    echo "  企业微信：https://${HOSTNAME}/wecom/receive"
    echo "  钉钉：https://${HOSTNAME}/dingtalk/receive"
    echo ""
    
    # 日志
    echo "查看实时日志:"
    echo "  docker logs openclaw-cloudflared -f"
    echo ""
}

# ============ 主程序 ============
main() {
    echo "========================================"
    echo "  Cloudflare Tunnel 自动配置脚本"
    echo "  OpenClaw 双向通道"
    echo "========================================"
    echo ""
    
    case "${1:-install}" in
        install)
            check_dependencies
            install_cloudflared
            cloudflared_login
            create_tunnel
            update_config
            configure_dns
            extract_token
            start_tunnel
            verify_connection
            show_status
            
            log_success "安装完成!"
            echo ""
            echo "下一步:"
            echo "1. 在企业微信后台配置 Webhook URL: https://${HOSTNAME}/wecom/receive"
            echo "2. 在钉钉后台配置 Webhook URL: https://${HOSTNAME}/dingtalk/receive"
            echo "3. 查看文档：${PROJECT_DIR}/README.md"
            ;;
        
        start)
            start_tunnel
            ;;
        
        stop)
            log_info "停止 Tunnel..."
            docker-compose -f docker-compose.cloudflared.yml down
            log_success "Tunnel 已停止"
            ;;
        
        status)
            show_status
            ;;
        
        logs)
            docker logs openclaw-cloudflared -f
            ;;
        
        clean)
            log_warn "清理 Tunnel..."
            docker-compose -f docker-compose.cloudflared.yml down
            cloudflared tunnel delete "$TUNNEL_NAME"
            rm -f "$CREDS_FILE" "${PROJECT_DIR}/.env"
            log_success "清理完成"
            ;;
        
        *)
            echo "用法：$0 {install|start|stop|status|logs|clean}"
            echo ""
            echo "  install  - 完整安装和配置（默认）"
            echo "  start    - 启动 Tunnel"
            echo "  stop     - 停止 Tunnel"
            echo "  status   - 查看状态"
            echo "  logs     - 查看日志"
            echo "  clean    - 清理所有配置"
            exit 1
            ;;
    esac
}

main "$@"
