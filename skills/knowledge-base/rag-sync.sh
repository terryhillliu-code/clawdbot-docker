#!/bin/bash
# RAG 知识库自动同步脚本
# 监控 ~/KnowledgeBase 目录，文件变化时自动触发增量同步
# 运行在 macOS 宿主机上

set -e

# ============ 配置 ============
WATCH_DIR="$HOME/KnowledgeBase"
CONTAINER_NAME="openclaw"
RAG_SCRIPT="/root/workspace/skills/knowledge-base/rag.py"
LOG_FILE="$HOME/.rag_sync.log"
DEBOUNCE_DELAY=3  # 防抖延迟（秒）

# ============ 颜色输出 ============
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_info() {
    log "${BLUE}[INFO]${NC} $1"
}

log_success() {
    log "${GREEN}[✓]${NC} $1"
}

log_warn() {
    log "${YELLOW}[!]${NC} $1"
}

log_error() {
    log "${RED}[✗]${NC} $1"
}

# ============ 检查依赖 ============
check_dependencies() {
    log_info "检查依赖..."
    
    # 检查 fswatch
    if ! command -v fswatch &> /dev/null; then
        log_error "fswatch 未安装"
        echo ""
        echo "请安装 fswatch:"
        echo "  brew install fswatch"
        echo ""
        exit 1
    fi
    log_success "fswatch 已安装"
    
    # 检查 Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker 未安装"
        exit 1
    fi
    log_success "Docker 已安装"
    
    # 检查 OpenClaw 容器
    if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        log_warn "OpenClaw 容器未运行，尝试启动..."
        docker start "${CONTAINER_NAME}" 2>/dev/null || {
            log_error "无法启动 OpenClaw 容器"
            exit 1
        }
        sleep 3
    fi
    log_success "OpenClaw 容器运行中"
    
    # 检查监控目录
    if [ ! -d "$WATCH_DIR" ]; then
        log_info "创建监控目录：$WATCH_DIR"
        mkdir -p "$WATCH_DIR"
    fi
    log_success "监控目录就绪"
}

# ============ 同步函数 ============
sync_knowledge() {
    local event_type="$1"
    local file_path="$2"
    
    log_info "检测到文件变化：$file_path (事件：$event_type)"
    
    # 防抖：等待几秒确保文件写入完成
    sleep "$DEBOUNCE_DELAY"
    
    # 检查文件是否仍然存在（排除删除事件）
    if [ "$event_type" != "Removed" ] && [ ! -f "$file_path" ]; then
        log_warn "文件已不存在，跳过"
        return
    fi
    
    # 执行增量同步
    log_info "触发增量同步..."
    
    if docker exec "${CONTAINER_NAME}" python3 "${RAG_SCRIPT}" incremental --dir "/root/KnowledgeBase" > /tmp/rag_sync_result.json 2>&1; then
        # 解析结果
        local imported=$(cat /tmp/rag_sync_result.json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('imported',[]))" 2>/dev/null || echo "[]")
        local total_chunks=$(cat /tmp/rag_sync_result.json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('total_chunks',0))" 2>/dev/null || echo "0")
        
        log_success "同步完成！导入 $total_chunks 个文本块"
        echo "$imported" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for item in data:
    print(f\"  - {item.get('file', 'unknown')} ({item.get('status', '')}): {item.get('chunks', 0)} chunks\")
" 2>/dev/null || true
    else
        log_error "同步失败"
        cat /tmp/rag_sync_result.json >> "$LOG_FILE"
    fi
}

# ============ 监控模式 ============
start_monitoring() {
    log_info "开始监控：$WATCH_DIR"
    log_info "按 Ctrl+C 停止"
    echo ""
    
    # fswatch 监控
    # -r: 递归
    # -i: 忽略模式
    # --event: 监听的事件类型
    # -0: 空字符分隔（适配文件名含空格）
    fswatch -r \
        --exclude=".*\.tmp$" \
        --exclude=".*\.swp$" \
        --exclude=".*~$" \
        --exclude="\.DS_Store" \
        --event=Created \
        --event=Updated \
        --event=Removed \
        --event=Renamed \
        -0 "$WATCH_DIR" | \
    while IFS= read -r -d '' file; do
        # 获取事件类型
        event=$(fswatch -1 --event-type "$file" 2>/dev/null || echo "Updated")
        
        # 同步
        sync_knowledge "$event" "$file"
        
        echo ""
    done
}

# ============ 一次性同步 ============
sync_once() {
    log_info "执行一次性同步..."
    sync_knowledge "Manual" "$WATCH_DIR"
}

# ============ 状态检查 ============
check_status() {
    log_info "RAG 同步服务状态"
    echo ""
    
    # 检查进程
    if pgrep -f "fswatch.*$WATCH_DIR" > /dev/null; then
        log_success "监控进程运行中"
    else
        log_warn "监控进程未运行"
    fi
    
    # 检查目录
    if [ -d "$WATCH_DIR" ]; then
        local file_count=$(find "$WATCH_DIR" -type f | wc -l)
        log_success "监控目录：$WATCH_DIR ($file_count 个文件)"
    else
        log_error "监控目录不存在"
    fi
    
    # 检查容器
    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        log_success "OpenClaw 容器运行中"
        
        # 检查挂载
        local mount_check=$(docker exec "${CONTAINER_NAME}" ls -la /root/KnowledgeBase 2>&1 | head -5)
        if echo "$mount_check" | grep -q "total"; then
            log_success "KnowledgeBase 目录已挂载"
        else
            log_warn "KnowledgeBase 目录可能未正确挂载"
        fi
    else
        log_error "OpenClaw 容器未运行"
    fi
}

# ============ 主程序 ============
main() {
    echo "========================================"
    echo "  RAG 知识库自动同步服务"
    echo "========================================"
    echo ""
    
    case "${1:-monitor}" in
        monitor)
            check_dependencies
            start_monitoring
            ;;
        sync)
            check_dependencies
            sync_once
            ;;
        status)
            check_status
            ;;
        install)
            # 安装为 LaunchAgent
            install_launch_agent
            ;;
        *)
            echo "用法：$0 {monitor|sync|status|install}"
            echo ""
            echo "  monitor  - 持续监控（默认）"
            echo "  sync     - 一次性同步"
            echo "  status   - 检查状态"
            echo "  install  - 安装为开机自启"
            exit 1
            ;;
    esac
}

# ============ 安装 LaunchAgent ============
install_launch_agent() {
    local SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    local PLIST_NAME="com.rag.knowledge.sync.plist"
    local LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
    
    log_info "安装 LaunchAgent..."
    
    mkdir -p "$LAUNCH_AGENTS_DIR"
    
    cat > "$LAUNCH_AGENTS_DIR/$PLIST_NAME" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.rag.knowledge.sync</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>${SCRIPT_DIR}/rag-sync.sh</string>
        <string>monitor</string>
    </array>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <true/>
    
    <key>StandardOutPath</key>
    <string>/tmp/rag-sync.out</string>
    
    <key>StandardErrorPath</key>
    <string>/tmp/rag-sync.err</string>
    
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin</string>
    </dict>
    
    <key>WorkingDirectory</key>
    <string>${HOME}</string>
</dict>
</plist>
EOF
    
    # 加载
    launchctl unload "$LAUNCH_AGENTS_DIR/$PLIST_NAME" 2>/dev/null || true
    launchctl load "$LAUNCH_AGENTS_DIR/$PLIST_NAME"
    
    log_success "LaunchAgent 已安装并启动"
    echo ""
    echo "管理命令:"
    echo "  卸载：launchctl unload ~/Library/LaunchAgents/$PLIST_NAME"
    echo "  加载：launchctl load ~/Library/LaunchAgents/$PLIST_NAME"
    echo "  日志：tail -f /tmp/rag-sync.out"
}

main "$@"
