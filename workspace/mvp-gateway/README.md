# MVP 交互层部署指南

**版本：** 1.0.0  
**日期：** 2026-02-21  
**状态：** ✅ 完成

---

## 📋 概述

本方案实现 OpenClaw 与企业微信/钉钉的双向通信：

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  企业微信   │────▶│  Cloudflare      │────▶│  OpenClaw       │
│  用户       │     │  Tunnel          │     │  容器 (18789)   │
└─────────────┘     └──────────────────┘     └─────────────────┘
       ▲                                              │
       │                                              ▼
       │                                     ┌─────────────────┐
       │                                     │  知微 (AI)      │
       │                                     └─────────────────┘
       │                                              │
       │                                              ▼
       │                                     ┌─────────────────┐
       └─────────────────────────────────────│  异步回复       │
                                             └─────────────────┘
```

---

## 🚀 快速开始

### 1. 部署 Cloudflare Tunnel

```bash
# 进入项目目录
cd /root/workspace/mvp-gateway

# 自动安装和配置
chmod +x cloudflared-setup.sh
./cloudflared-setup.sh install
```

**输出示例：**
```
========================================
  Cloudflare Tunnel 自动配置脚本
  OpenClaw 双向通道
========================================

[INFO] 检查依赖...
[✓] Docker 已安装
[✓] docker-compose 已安装
[✓] cloudflared CLI 已安装

[INFO] 登录 Cloudflare Zero Trust...
[✓] 登录成功

[INFO] 创建隧道：openclaw-gateway...
[✓] 凭证文件已保存到：/root/workspace/mvp-gateway/credentials.json

[INFO] 配置 DNS 路由...
[✓] DNS 路由已配置：openclaw.your-domain.com

[INFO] 启动 Cloudflare Tunnel...
[✓] Cloudflare Tunnel 已启动

Webhook 端点:
  企业微信：https://openclaw.your-domain.com/wecom/receive
  钉钉：https://openclaw.your-domain.com/dingtalk/receive
```

### 2. 配置环境变量

```bash
# 加载环境变量
source /root/workspace/mvp-gateway/.env

# 验证
echo $CLOUDFLARE_HOSTNAME
```

### 3. 部署企业微信 Bot

```bash
# 设置企业微信配置
cat > /root/workspace/skills/wecom-bot/.env << EOF
WECOM_CORP_ID=your_corp_id
WECOM_AGENT_ID=1000001
WECOM_SECRET=your_secret
WECOM_TOKEN=your_token
WECOM_ENCODING_AES_KEY=your_aes_key
EOF

# 测试发送
cd /root/workspace/skills/wecom-bot
python3 wecom.py text --user "test_user" --content "测试消息"
```

### 4. 启动 Webhook 接收器

```bash
# 后台运行
nohup python3 /root/workspace/skills/wecom-bot/receive.py --port 18789 &

# 或使用 Docker
docker run -d \
  --name wecom-receiver \
  -p 18789:18789 \
  -v /root/workspace/skills/wecom-bot:/app \
  -v /root/downloads/wecom-sessions:/sessions \
  -e WECOM_CORP_ID=$WECOM_CORP_ID \
  -e WECOM_AGENT_ID=$WECOM_AGENT_ID \
  -e WECOM_SECRET=$WECOM_SECRET \
  python:3.11-slim \
  python3 /app/receive.py
```

### 5. 启动异步回复处理器

```bash
# 后台运行
nohup python3 /root/workspace/skills/wecom-bot/reply.py &
```

---

## 📁 文件结构

```
/root/workspace/
├── mvp-gateway/
│   ├── cloudflared-config.yml          # Tunnel 配置
│   ├── docker-compose.cloudflared.yml  # Tunnel Docker 配置
│   ├── cloudflared-setup.sh            # 自动安装脚本
│   ├── README.md                       # 本文档
│   └── .env                            # 环境变量（生成）
│
└── skills/
    └── wecom-bot/
        ├── SKILL.md                    # 技能文档
        ├── wecom.py                    # 主程序（发送/接收/分发）
        ├── receive.py                  # Webhook 接收器
        ├── reply.py                    # 异步回复处理器
        ├── README.md                   # 使用文档
        └── .env                        # 企业微信配置
```

---

## 🔧 详细配置

### 企业微信后台配置

#### 1. 创建自建应用

1. 登录 [企业微信管理后台](https://work.weixin.qq.com/)
2. 应用管理 → 应用 → 创建应用
3. 填写应用信息（名称、图标、描述）
4. 记录以下信息：
   - **CorpID**（企业 ID）
   - **AgentID**（应用 ID）
   - **Secret**（应用密钥）

#### 2. 配置接收消息服务器

1. 应用详情 → 接收消息服务器配置
2. 填写：
   - **URL**: `https://openclaw.your-domain.com/wecom/receive`
   - **Token**: 自定义令牌（与 `.env` 中 `WECOM_TOKEN` 一致）
   - **EncodingAESKey**: 点击自动生成（与 `.env` 中一致）
3. 点击"保存"，企业微信会发送验证请求
4. 验证通过后显示"已验证"

#### 3. 配置可信域名

1. 应用详情 → 企业可信 IP
2. 添加域名：`openclaw.your-domain.com`
3. 验证域名所有权（上传验证文件到 Cloudflare Pages）

#### 4. 配置应用可见范围

1. 应用详情 → 可见范围
2. 添加需要使用的部门或成员
3. 确保测试用户在可见范围内

---

### Cloudflare Zero Trust 配置

#### 1. 访问策略（可选但推荐）

1. 登录 [Cloudflare Zero Trust Dashboard](https://one.dash.cloudflare.com/)
2. Access → Policies → Add Policy
3. 配置：
   - **Policy Name**: Allow WeCom Webhook
   - **Action**: Allow
   - **Configure rules**:
     - Selector: `IP Source`
     - Operator: `is in`
     - Value: 企业微信服务器 IP 段

**企业微信服务器 IP 段：**
```
140.143.0.0/16
140.143.128.0/17
140.143.255.0/24
```

#### 2. WAF 规则（可选）

1. Security → WAF → Create Rule
2. 配置：
   - **Rule Name**: Protect WeCom Webhook
   - **Field**: `URI Path`
   - **Operator**: `contains`
   - **Value**: `/wecom/`
   - **Action**: Block (if not from allowed IPs)

---

## 🧪 测试验证

### 1. 测试 Tunnel 连接

```bash
# 查看 Tunnel 状态
docker logs openclaw-cloudflared -f | grep "Route updated"

# 测试端点可达性
curl -I https://openclaw.your-domain.com/wecom/receive

# 应返回 405 Method Not Allowed（GET 不允许，正常）
```

### 2. 测试 Webhook 接收

```bash
# 模拟企业微信 POST
curl -X POST https://openclaw.your-domain.com/wecom/receive \
  -H "Content-Type: application/json" \
  -d '{
    "ToUserName": "test_corp_id",
    "FromUserName": "test_user",
    "MsgType": "text",
    "Content": "测试消息",
    "MsgId": "test_msg_id",
    "CreateTime": 1234567890
  }'

# 应返回：{"status": "success", "session_id": "wecom_test_user_xxx"}
```

### 3. 测试消息发送

```bash
# 发送文本消息
python3 /root/workspace/skills/wecom-bot/wecom.py text \
  --user "test_user" \
  --content "这是一条测试消息"

# 发送 Markdown 消息
python3 /root/workspace/skills/wecom-bot/wecom.py markdown \
  --user "test_user" \
  --title "测试标题" \
  --content "### 测试内容\n\n这是一条 **Markdown** 消息"
```

### 4. 测试任务分发

```bash
# 分发任务
python3 /root/workspace/skills/wecom-bot/wecom.py dispatch \
  --user "test_user" \
  --query "今天天气怎么样？"

# 查看生成的任务文件
cat /root/downloads/wecom-sessions/task_wecom_test_user_*.json
```

### 5. 测试异步回复

```bash
# 手动回复（测试）
python3 /root/workspace/skills/wecom-bot/wecom.py reply \
  --session "wecom_test_user_1234567890" \
  --content "这是测试回复"
```

---

## 🔍 监控和日志

### 日志位置

```bash
# Cloudflare Tunnel
docker logs openclaw-cloudflared -f

# Webhook 接收
tail -f /var/log/wecom/receive.log

# 异步回复
tail -f /var/log/wecom/reply.log

# 会话数据
ls -lht /root/downloads/wecom-sessions/
```

### 健康检查

```bash
# 检查 Tunnel 状态
docker inspect openclaw-cloudflared | jq '.[0].State.Health.Status'

# 检查 Token 有效性
python3 /root/workspace/skills/wecom-bot/wecom.py token --check

# 检查待处理任务
ls /root/downloads/wecom-sessions/task_*.json 2>/dev/null | wc -l
```

---

## 🛠️ 故障排查

### 问题 1: Tunnel 无法连接

**症状：** `docker logs` 显示 "Connection failed"

**解决：**
```bash
# 1. 检查凭证文件
cat /root/workspace/mvp-gateway/credentials.json

# 2. 重新登录
cloudflared tunnel login

# 3. 重建隧道
./cloudflared-setup.sh clean
./cloudflared-setup.sh install
```

### 问题 2: Webhook 验证失败

**症状：** 企业微信后台显示 "验证失败"

**解决：**
```bash
# 1. 检查 Token 配置
cat /root/workspace/skills/wecom-bot/.env | grep TOKEN

# 2. 测试签名验证
python3 /root/workspace/skills/wecom-bot/wecom.py verify \
  --timestamp "1234567890" \
  --nonce "abc123" \
  --signature "xxx"

# 3. 检查 URL 是否正确
# 必须与 Cloudflare Tunnel 配置的 hostname 一致
```

### 问题 3: 消息发送失败

**症状：** `errcode: 40014` 或 `invalid access_token`

**解决：**
```bash
# 1. 刷新 Token
python3 /root/workspace/skills/wecom-bot/wecom.py token --refresh

# 2. 检查 Secret 配置
cat /root/workspace/skills/wecom-bot/.env | grep SECRET

# 3. 检查 AgentID
cat /root/workspace/skills/wecom-bot/.env | grep AGENT_ID
```

### 问题 4: 异步回复不工作

**症状：** 任务完成但用户未收到回复

**解决：**
```bash
# 1. 检查 reply.py 是否在运行
ps aux | grep reply.py

# 2. 查看回复日志
tail -f /var/log/wecom/reply.log

# 3. 检查任务状态
cat /root/downloads/wecom-sessions/task_*.json | jq '.status'

# 4. 手动触发回复
python3 /root/workspace/skills/wecom-bot/reply.py --once \
  --session "wecom_user_xxx" \
  --content "手动回复测试"
```

---

## 📊 性能优化

### 1. 会话存储优化

默认使用文件系统存储，生产环境建议切换到 Redis：

```python
# 修改 wecom.py 中的 save_session 和 load_session
import redis

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def save_session(session_id: str, data: dict):
    redis_client.setex(
        f"session:{session_id}",
        3600,  # 1 小时过期
        json.dumps(data, ensure_ascii=False)
    )

def load_session(session_id: str) -> dict:
    data = redis_client.get(f"session:{session_id}")
    return json.loads(data) if data else {}
```

### 2. 并发处理

使用多线程处理并发 Webhook 请求：

```python
# 修改 receive.py
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=10)

def do_POST(self):
    # ... 解析消息 ...
    executor.submit(dispatch_to_openclaw, user_id, content, session_id)
```

### 3. 消息队列

使用 Redis/RabbitMQ 替代文件系统：

```bash
# 安装 Redis
docker run -d --name redis -p 6379:6379 redis:latest

# 修改任务分发逻辑
# 使用 Redis List 作为任务队列
redis_client.lpush("wecom:tasks", json.dumps(task_data))
```

---

## 🔐 安全建议

### 1. 最小权限原则

- 企业微信应用只开放必要权限
- Cloudflare Tunnel 只暴露 18789 端口
- 使用访问策略限制来源 IP

### 2. 定期轮换密钥

```bash
# 每月轮换一次
# 1. 企业微信后台生成新 Secret
# 2. 更新 .env 文件
# 3. 重启服务
docker restart openclaw-cloudflared
pkill -f receive.py && nohup python3 receive.py &
```

### 3. 日志审计

```bash
# 保留 30 天日志
find /var/log/wecom -name "*.log" -mtime +30 -delete

# 定期审查异常
grep "ERROR" /var/log/wecom/*.log | tail -100
```

---

## 📈 扩展方案

### 支持钉钉 Bot

```bash
# 复制 wecom-bot 目录
cp -r /root/workspace/skills/wecom-bot /root/workspace/skills/dingtalk-bot

# 修改 API 端点
sed -i 's/qyapi.weixin.qq.com/oapi.dingtalk.com/g' dingtalk-bot/dingtalk.py

# 修改 Webhook 路径
sed -i 's|/wecom/|/dingtalk/|g' dingtalk-bot/receive.py
```

### 支持多租户

```python
# 添加租户隔离
def dispatch_to_openclaw(user_id: str, query: str, tenant_id: str):
    session_id = f"wecom_{tenant_id}_{user_id}_{int(time.time())}"
    # ...
```

### 集成 OpenClaw 技能系统

```python
# 在 receive.py 中调用 OpenClaw sessions_send
from openclaw import sessions_send

def handle_message(user_id: str, content: str):
    # 发送到 OpenClaw 主会话
    sessions_send(
        sessionKey="main",
        message=f"[来自企业微信 {user_id}]: {content}"
    )
```

---

## 📞 技术支持

- **Cloudflare 文档**: https://developers.cloudflare.com/cloudflare-one/
- **企业微信 API**: https://developer.work.weixin.qq.com/document
- **OpenClaw 文档**: https://docs.openclaw.ai

---

**部署完成！** 🎉

下一步：在企业微信中向机器人发送消息测试。
