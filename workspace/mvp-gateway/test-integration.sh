#!/bin/bash
# MVP 交互层集成测试脚本
# 测试 Cloudflare Tunnel + 企业微信 Bot 完整流程

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[✓]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[!]${NC} $1"; }
log_error() { echo -e "${RED}[✗]${NC} $1"; }

# 测试计数器
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

test_result() {
    local name="$1"
    local result="$2"
    
    TESTS_RUN=$((TESTS_RUN + 1))
    
    if [ "$result" = "pass" ]; then
        TESTS_PASSED=$((TESTS_PASSED + 1))
        log_success "[测试通过] $name"
    else
        TESTS_FAILED=$((TESTS_FAILED + 1))
        log_error "[测试失败] $name"
    fi
}

echo "========================================"
echo "  MVP 交互层集成测试"
echo "  Cloudflare Tunnel + 企业微信 Bot"
echo "========================================"
echo ""

# ============ 1. 检查环境 ============
log_info "检查环境配置..."

if [ -f "/root/workspace/mvp-gateway/.env" ]; then
    source /root/workspace/mvp-gateway/.env
    test_result "环境变量文件" "pass"
else
    test_result "环境变量文件" "fail"
    log_warn "环境变量文件不存在，部分测试将跳过"
fi

if [ -f "/root/workspace/skills/wecom-bot/.env" ]; then
    source /root/workspace/skills/wecom-bot/.env
    test_result "企业微信配置" "pass"
else
    test_result "企业微信配置" "fail"
    log_warn "企业微信配置不存在，发送测试将跳过"
fi

# ============ 2. 检查 Tunnel 状态 ============
log_info "检查 Cloudflare Tunnel..."

if docker ps 2>/dev/null | grep -q "openclaw-cloudflared"; then
    TUNNEL_STATUS=$(docker inspect openclaw-cloudflared | jq -r '.[0].State.Status')
    if [ "$TUNNEL_STATUS" = "running" ]; then
        test_result "Tunnel 容器运行" "pass"
    else
        test_result "Tunnel 容器运行" "fail"
    fi
else
    test_result "Tunnel 容器运行" "fail"
    log_warn "Tunnel 容器未运行"
fi

# ============ 3. 检查 Webhook 端口 ============
log_info "检查 Webhook 端口 18789..."

if netstat -tlnp 2>/dev/null | grep -q ":18789" || ss -tlnp 2>/dev/null | grep -q ":18789"; then
    test_result "Webhook 端口监听" "pass"
else
    test_result "Webhook 端口监听" "fail"
    log_warn "端口 18789 未监听"
fi

# ============ 4. 测试本地 Webhook ============
log_info "测试本地 Webhook 接收..."

RESPONSE=$(curl -s -X POST http://localhost:18789/wecom/receive \
  -H "Content-Type: application/json" \
  -d '{
    "ToUserName": "test_corp_id",
    "FromUserName": "test_user",
    "MsgType": "text",
    "Content": "测试消息",
    "MsgId": "test_msg_id",
    "CreateTime": 1234567890
  }' 2>/dev/null || echo '{"error": "connection_failed"}')

if echo "$RESPONSE" | grep -q "session_id"; then
    test_result "Webhook 接收测试" "pass"
    log_info "响应：$RESPONSE"
else
    test_result "Webhook 接收测试" "fail"
    log_warn "响应：$RESPONSE"
fi

# ============ 5. 测试 Tunnel 公网可达性 ============
log_info "测试 Tunnel 公网端点..."

if [ -n "$CLOUDFLARE_HOSTNAME" ]; then
    RESPONSE=$(curl -s -I "https://${CLOUDFLARE_HOSTNAME}/wecom/receive" 2>/dev/null | head -1)
    if echo "$RESPONSE" | grep -q "405\|200\|403"; then
        # 405 Method Not Allowed 是正常的（GET 不允许）
        test_result "Tunnel 公网可达" "pass"
        log_info "响应：$RESPONSE"
    else
        test_result "Tunnel 公网可达" "fail"
        log_warn "响应：$RESPONSE"
    fi
else
    test_result "Tunnel 公网可达" "fail"
    log_warn "CLOUDFLARE_HOSTNAME 未配置"
fi

# ============ 6. 测试企业微信 Token ============
log_info "测试企业微信 Token..."

if [ -n "$WECOM_CORP_ID" ] && [ -n "$WECOM_SECRET" ]; then
    cd /root/workspace/skills/wecom-bot
    TOKEN_CHECK=$(python3 wecom.py token --check 2>/dev/null || echo '{"has_token": false}')
    
    if echo "$TOKEN_CHECK" | grep -q '"has_token": true'; then
        test_result "Token 缓存存在" "pass"
    else
        test_result "Token 缓存存在" "fail"
        log_info "尝试刷新 Token..."
        python3 wecom.py token --refresh 2>/dev/null || true
    fi
else
    test_result "Token 缓存存在" "fail"
    log_warn "企业微信配置不完整"
fi

# ============ 7. 测试消息发送 ============
log_info "测试消息发送..."

if [ -n "$WECOM_CORP_ID" ] && [ -n "$WECOM_AGENT_ID" ]; then
    cd /root/workspace/skills/wecom-bot
    SEND_RESULT=$(python3 wecom.py text --user "test" --content "集成测试" 2>&1)
    
    if echo "$SEND_RESULT" | grep -q '"errcode": 0'; then
        test_result "消息发送测试" "pass"
    else
        test_result "消息发送测试" "fail"
        log_warn "结果：$SEND_RESULT"
    fi
else
    test_result "消息发送测试" "fail"
    log_warn "企业微信配置不完整，跳过发送测试"
fi

# ============ 8. 测试任务分发 ============
log_info "测试任务分发..."

cd /root/workspace/skills/wecom-bot
DISPATCH_RESULT=$(python3 wecom.py dispatch --user "test_user" --query "测试问题" 2>/dev/null)

if echo "$DISPATCH_RESULT" | grep -q '"status": "dispatched"'; then
    test_result "任务分发测试" "pass"
    
    # 检查任务文件是否生成
    TASK_FILE=$(echo "$DISPATCH_RESULT" | grep -o '"task_file": "[^"]*"' | cut -d'"' -f4)
    if [ -n "$TASK_FILE" ] && [ -f "$TASK_FILE" ]; then
        test_result "任务文件生成" "pass"
    else
        test_result "任务文件生成" "fail"
    fi
else
    test_result "任务分发测试" "fail"
    log_warn "结果：$DISPATCH_RESULT"
fi

# ============ 9. 测试会话管理 ============
log_info "测试会话管理..."

cd /root/workspace/skills/wecom-bot

# 保存会话
SAVE_RESULT=$(python3 wecom.py context --save --session "test_integration" --data '{"test": "value"}' 2>/dev/null)
if echo "$SAVE_RESULT" | grep -q '"status": "saved"'; then
    test_result "会话保存测试" "pass"
else
    test_result "会话保存测试" "fail"
fi

# 读取会话
GET_RESULT=$(python3 wecom.py context --get --session "test_integration" 2>/dev/null)
if echo "$GET_RESULT" | grep -q '"test": "value"'; then
    test_result "会话读取测试" "pass"
else
    test_result "会话读取测试" "fail"
fi

# ============ 10. 检查目录结构 ============
log_info "检查目录结构..."

CHECKS_PASSED=0
CHECKS_TOTAL=0

# 检查必要目录
for dir in "/root/downloads/wecom-sessions" "/root/workspace/mvp-gateway" "/root/workspace/skills/wecom-bot"; do
    CHECKS_TOTAL=$((CHECKS_TOTAL + 1))
    if [ -d "$dir" ]; then
        CHECKS_PASSED=$((CHECKS_PASSED + 1))
    fi
done

# 检查必要文件
for file in "/root/workspace/mvp-gateway/cloudflared-config.yml" \
            "/root/workspace/skills/wecom-bot/wecom.py" \
            "/root/workspace/skills/wecom-bot/receive.py" \
            "/root/workspace/skills/wecom-bot/reply.py"; do
    CHECKS_TOTAL=$((CHECKS_TOTAL + 1))
    if [ -f "$file" ]; then
        CHECKS_PASSED=$((CHECKS_PASSED + 1))
    fi
done

if [ "$CHECKS_PASSED" -eq "$CHECKS_TOTAL" ]; then
    test_result "目录结构检查" "pass"
else
    test_result "目录结构检查" "fail"
    log_info "通过：$CHECKS_PASSED/$CHECKS_TOTAL"
fi

# ============ 测试总结 ============
echo ""
echo "========================================"
echo "  测试总结"
echo "========================================"
echo ""
echo "  总测试数：$TESTS_RUN"
echo -e "  ${GREEN}通过：$TESTS_PASSED${NC}"
echo -e "  ${RED}失败：$TESTS_FAILED${NC}"
echo ""

if [ "$TESTS_FAILED" -eq 0 ]; then
    echo -e "${GREEN}✓ 所有测试通过！MVP 交互层已就绪${NC}"
    echo ""
    echo "下一步:"
    echo "1. 在企业微信后台配置 Webhook URL"
    echo "2. 向机器人发送消息测试"
    echo "3. 查看日志：tail -f /var/log/wecom/receive.log"
else
    echo -e "${YELLOW}! 部分测试失败，请检查警告信息${NC}"
    echo ""
    echo "故障排查:"
    echo "1. 查看 Tunnel 日志：docker logs openclaw-cloudflared -f"
    echo "2. 查看 Webhook 日志：tail -f /var/log/wecom/receive.log"
    echo "3. 查看配置：cat /root/workspace/mvp-gateway/.env"
fi

echo ""

# 退出码
if [ "$TESTS_FAILED" -eq 0 ]; then
    exit 0
else
    exit 1
fi
