---
name: wecom-bot
description: 企业微信机器人 - 双向通信，支持接收消息和异步回复
metadata: { "openclaw": { "emoji": "💬" } }
---

# 企业微信机器人 (双向通信)

## 描述

企业微信机器人技能，支持：
- **接收消息**：通过 Webhook 接收用户发送的消息
- **任务分发**：将用户问题转发给知微处理
- **异步回复**：处理完成后异步回复用户

## 架构

```
企业微信用户
    ↓ 发送消息
企业微信服务器
    ↓ Webhook POST
Cloudflare Tunnel (公网穿透)
    ↓ 路由
OpenClaw 容器 (18789 端口)
    ↓ 消息处理
wecom-bot/receive.py
    ↓ 调用
OpenClaw 任务系统
    ↓ 处理
知微 (AI 助手)
    ↓ 回复
wecom-bot/reply.py
    ↓ 发送
企业微信 API
    ↓ 推送
企业微信用户
```

## 触发方式

### 自动触发（Webhook）
- 企业微信用户发送消息到机器人
- Webhook 自动调用 `receive.py` 处理

### 手动触发
- "发送消息到企业微信"
- "回复用户 <用户 ID> <消息内容>"

## 使用方法

### 前置条件

1. **企业微信应用配置**
   - 创建企业微信自建应用
   - 获取 CorpID、AgentID、Secret
   - 配置可信域名（Cloudflare Tunnel 域名）

2. **Cloudflare Tunnel**
   - 部署 Tunnel 将 18789 端口暴露
   - Webhook URL: `https://openclaw.your-domain.com/wecom/receive`

3. **环境变量**
   ```bash
   WECOM_CORP_ID=your_corp_id
   WECOM_AGENT_ID=your_agent_id
   WECOM_SECRET=your_secret
   WECOM_TOKEN=your_token
   WECOM_ENCODING_AES_KEY=your_aes_key
   ```

### 接收消息（Webhook 自动）

```bash
# 企业微信 POST 到 Webhook
POST https://openclaw.your-domain.com/wecom/receive

# 请求体
{
  "ToUserName": "企业微信 CorpID",
  "FromUserName": "用户 UserID",
  "MsgType": "text",
  "Content": "用户消息内容",
  "MsgId": "消息 ID",
  "CreateTime": 1234567890
}
```

### 发送消息

```bash
# 发送文本消息
python3 /root/workspace/skills/wecom-bot/wecom.py text --user "UserID" --content "消息内容"

# 发送 Markdown 消息
python3 /root/workspace/skills/wecom-bot/wecom.py markdown --user "UserID" --title "标题" --content "Markdown 内容"

# 异步回复（带会话上下文）
python3 /root/workspace/skills/wecom-bot/wecom.py reply --session "会话 ID" --content "回复内容"
```

### 任务分发

```bash
# 将用户问题转发给知微
python3 /root/workspace/skills/wecom-bot/wecom.py dispatch --user "UserID" --query "用户问题"

# 示例
python3 /root/workspace/skills/wecom-bot/wecom.py dispatch --user "zhangsan" --query "今天天气怎么样？"
```

## 示例

### 完整交互流程

1. **用户发送消息**
   ```
   用户：今天北京天气如何？
   ```

2. **Webhook 接收**
   ```bash
   # 自动调用 receive.py
   python3 /root/workspace/skills/wecom-bot/receive.py
   ```

3. **任务分发**
   ```bash
   # 调用天气技能
   python3 /root/workspace/skills/weather/weather.py --location "北京"
   ```

4. **异步回复**
   ```bash
   # 回复用户
   python3 /root/workspace/skills/wecom-bot/wecom.py text --user "zhangsan" --content "北京今天晴，气温 15-25°C"
   ```

## 配置

### 企业微信后台配置

1. **创建应用**
   - 登录企业微信管理后台
   - 应用管理 → 创建自建应用
   - 记录 CorpID、AgentID、Secret

2. **配置 Webhook**
   - 应用详情 → 接收消息服务器配置
   - URL: `https://openclaw.your-domain.com/wecom/receive`
   - Token: 自定义令牌
   - EncodingAESKey: 自动生成

3. **设置可信域名**
   - 应用详情 → 企业可信 IP
   - 添加 Cloudflare Tunnel 域名

### 环境变量

```bash
# .env 文件
WECOM_CORP_ID=wwxxxxxxxxxxxx
WECOM_AGENT_ID=1000001
WECOM_SECRET=xxxxxxxxxxxxxxxx
WECOM_TOKEN=your_token
WECOM_ENCODING_AES_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
WECOM_WEBHOOK_PORT=18789
```

## 输出格式

### 接收消息输出

```json
{
  "status": "received",
  "user_id": "zhangsan",
  "message_type": "text",
  "content": "用户消息内容",
  "timestamp": 1234567890,
  "session_id": "session_abc123"
}
```

### 发送消息输出

```json
{
  "status": "sent",
  "user_id": "zhangsan",
  "message_type": "text",
  "message_id": "msg_xxxxxxxxxx",
  "timestamp": 1234567890
}
```

## 会话管理

### 会话 ID 生成

```python
# 基于用户 ID + 时间戳
session_id = f"session_{userid}_{timestamp}"
```

### 会话上下文

```bash
# 保存会话上下文
python3 /root/workspace/skills/wecom-bot/wecom.py context --save --session "session_123" --data "上下文数据"

# 读取会话上下文
python3 /root/workspace/skills/wecom-bot/wecom.py context --get --session "session_123"
```

## 安全配置

### 消息验证

- 验证企业微信签名
- 验证消息时间戳（防重放）
- 验证 CorpID 匹配

### 访问控制

- IP 白名单（企业微信服务器）
- Token 验证
- 消息加密（AES）

## 故障排查

### Webhook 不接收

```bash
# 检查 Tunnel 状态
docker logs openclaw-cloudflared -f

# 测试端点
curl -X POST https://openclaw.your-domain.com/wecom/receive -d '{"test": true}'

# 查看日志
tail -f /var/log/wecom/receive.log
```

### 发送失败

```bash
# 检查 Token
python3 /root/workspace/skills/wecom-bot/wecom.py token --check

# 测试发送
python3 /root/workspace/skills/wecom-bot/wecom.py text --user "test" --content "测试"

# 查看错误日志
tail -f /var/log/wecom/send.log
```

## 相关文件

- `wecom.py` - 主程序（发送/接收/任务分发）
- `receive.py` - Webhook 接收处理器
- `reply.py` - 异步回复处理器
- `context.py` - 会话上下文管理
- `SKILL.md` - 本文档
