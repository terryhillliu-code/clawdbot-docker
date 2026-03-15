# 企业微信 Bot Skill

**版本：** 1.0.0  
**日期：** 2026-02-21

---

## 📋 功能概述

企业微信双向通信机器人，支持：

- ✅ **接收消息**：通过 Webhook 接收用户发送的消息
- ✅ **任务分发**：将用户问题转发给知微处理
- ✅ **异步回复**：处理完成后异步回复用户
- ✅ **会话管理**：保存会话上下文，支持多轮对话
- ✅ **消息类型**：文本、Markdown、任务卡片

---

## 🚀 快速开始

### 1. 配置企业微信

在企业微信管理后台获取：
- CorpID（企业 ID）
- AgentID（应用 ID）
- Secret（应用密钥）
- Token（接收消息服务器 Token）
- EncodingAESKey（接收消息服务器 AES Key）

### 2. 设置环境变量

```bash
cat > /root/workspace/skills/wecom-bot/.env << EOF
WECOM_CORP_ID=wwxxxxxxxxxxxx
WECOM_AGENT_ID=1000001
WECOM_SECRET=xxxxxxxxxxxxxxxx
WECOM_TOKEN=your_token
WECOM_ENCODING_AES_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
EOF
```

### 3. 测试发送

```bash
cd /root/workspace/skills/wecom-bot

# 发送文本消息
python3 wecom.py text --user "UserID" --content "Hello, 这是一条测试消息"

# 发送 Markdown 消息
python3 wecom.py markdown --user "UserID" --title "测试" --content "### 标题\n\n**粗体** 和 *斜体*"
```

---

## 📖 命令参考

### 发送消息

#### 文本消息

```bash
python3 wecom.py text --user "UserID" --content "消息内容"
```

#### Markdown 消息

```bash
python3 wecom.py markdown --user "UserID" --title "标题" --content "Markdown 内容"
```

**Markdown 支持：**
- 标题：`### 标题`
- 粗体：`**粗体**`
- 斜体：`*斜体*`
- 链接：`[文字](url)`
- 列表：`- 项目` 或 `1. 项目`

#### 任务卡片

```bash
python3 wecom.py taskcard --user "UserID" \
  --title "任务标题" \
  --description "任务描述" \
  --url "https://example.com"
```

### 异步回复

```bash
python3 wecom.py reply --session "wecom_user_1234567890" --content "回复内容"
```

### 任务分发

```bash
python3 wecom.py dispatch --user "UserID" --query "用户问题"
```

### 会话管理

```bash
# 保存会话
python3 wecom.py context --save --session "session_123" --data '{"key": "value"}'

# 读取会话
python3 wecom.py context --get --session "session_123"
```

### Token 管理

```bash
# 检查 Token 状态
python3 wecom.py token --check

# 刷新 Token
python3 wecom.py token --refresh
```

### 签名验证

```bash
python3 wecom.py verify \
  --timestamp "1234567890" \
  --nonce "abc123" \
  --signature "xxx"
```

---

## 🔄 完整交互流程

### 场景：用户提问 → 知微处理 → 异步回复

```
1. 用户在企业微信发送消息
   "今天北京天气如何？"
   
   ↓

2. 企业微信服务器 POST 到 Webhook
   POST https://openclaw.your-domain.com/wecom/receive
   Body: {"FromUserName": "user123", "Content": "今天北京天气如何？", ...}
   
   ↓

3. receive.py 接收并保存消息
   - 生成 session_id: wecom_user123_1708567890
   - 保存到 /root/downloads/wecom-sessions/msg_wecom_user123_1708567890.json
   - 创建任务 /root/downloads/wecom-sessions/task_wecom_user123_1708567890.json
   
   ↓

4. 任务分发到 OpenClaw（示例：调用天气技能）
   python3 /root/workspace/skills/weather/weather.py --location "北京"
   
   ↓

5. 更新会话状态为 completed
   {
     "user_id": "user123",
     "status": "completed",
     "reply": "北京今天晴，气温 15-25°C"
   }
   
   ↓

6. reply.py 检测到任务完成，发送回复
   python3 wecom.py reply --session "wecom_user123_1708567890" \
     --content "北京今天晴，气温 15-25°C"
   
   ↓

7. 用户收到回复
```

---

## 📁 文件说明

| 文件 | 用途 | 大小 |
|---|---|---|
| `wecom.py` | 主程序（发送/接收/分发） | 13.6KB |
| `receive.py` | Webhook 接收器 | 6.3KB |
| `reply.py` | 异步回复处理器 | 6.3KB |
| `SKILL.md` | 技能文档 | 4.2KB |
| `README.md` | 本文档 | - |
| `.env` | 配置文件（需创建） | - |

---

## 🗂️ 数据存储

### 会话数据

位置：`/root/downloads/wecom-sessions/`

**文件命名：**
- `session_*.json` - 会话上下文
- `task_*.json` - 待处理任务
- `msg_*.json` - 原始消息
- `done/` - 已完成任务

**会话数据结构：**
```json
{
  "user_id": "zhangsan",
  "query": "今天天气怎么样？",
  "status": "completed",
  "reply": "北京今天晴，气温 15-25°C",
  "created_at": "2026-02-21T23:45:00",
  "updated_at": "2026-02-21T23:45:30"
}
```

### Access Token 缓存

位置：`/root/downloads/wecom-sessions/access_token.json`

```json
{
  "access_token": "ACCESS_TOKEN_STRING",
  "expires_at": 1708575000
}
```

---

## 🔧 高级配置

### 自定义端口

```bash
# 默认 18789，可自定义
python3 receive.py --port 8080
```

### 测试模式

```bash
# 模拟接收消息
python3 receive.py --test
```

### 单次回复

```bash
# 不启动循环，只处理一次
python3 reply.py --once --session "session_123" --content "回复"
```

---

## 🧪 测试用例

### 1. 发送文本消息

```bash
python3 wecom.py text --user "test" --content "测试"
# 预期：{"errcode": 0, "errmsg": "ok"}
```

### 2. 发送 Markdown

```bash
python3 wecom.py markdown --user "test" --title "测试" --content "### 标题"
# 预期：{"errcode": 0, "errmsg": "ok"}
```

### 3. 分发任务

```bash
python3 wecom.py dispatch --user "test" --query "测试问题"
# 预期：{"status": "dispatched", "session_id": "wecom_test_xxx"}
```

### 4. 会话管理

```bash
# 保存
python3 wecom.py context --save --session "test" --data '{"foo": "bar"}'

# 读取
python3 wecom.py context --get --session "test"
# 预期：{"session_id": "test", "data": {"foo": "bar"}}
```

---

## 🛠️ 故障排查

### 错误码对照表

| 错误码 | 说明 | 解决 |
|---|---|---|
| 0 | 成功 | - |
| 40014 | invalid access_token | 刷新 Token |
| 40016 | invalid userid | 检查 UserID 是否在可见范围 |
| 40020 | invalid agentid | 检查 AgentID 配置 |
| 40127 | message type not allowed | 检查消息类型 |
| 40160 | illegal external userid | UserID 格式错误 |
| 41009 | missing secret | Secret 未配置 |
| 42001 | access_token expired | Token 过期，自动刷新 |
| 45009 | api freq limit | 频率限制，稍后重试 |

### 常见问题

**Q: 消息发送失败？**
```bash
# 1. 检查配置
cat .env

# 2. 刷新 Token
python3 wecom.py token --refresh

# 3. 查看错误详情
python3 wecom.py text --user "test" --content "test" 2>&1 | jq
```

**Q: Webhook 不接收？**
```bash
# 1. 检查端口
netstat -tlnp | grep 18789

# 2. 查看日志
tail -f /var/log/wecom/receive.log

# 3. 测试端点
curl -X POST http://localhost:18789/wecom/receive -d '{"test": true}'
```

**Q: 异步回复不工作？**
```bash
# 1. 检查 reply.py 运行状态
ps aux | grep reply.py

# 2. 查看待处理任务
ls /root/downloads/wecom-sessions/task_*.json

# 3. 手动触发
python3 reply.py --once --session "xxx" --content "手动回复"
```

---

## 📊 性能指标

### 默认配置

| 指标 | 值 |
|---|---|
| 消息接收延迟 | < 1 秒 |
| 任务处理超时 | 300 秒 |
| 会话过期时间 | 3600 秒 |
| Token 缓存时间 | 7200 秒 |
| 回复检查间隔 | 5 秒 |

### 优化建议

- **高并发场景**：使用 Redis 替代文件系统
- **多轮对话**：延长会话过期时间
- **大批量发送**：实现消息队列和批量发送

---

## 🔐 安全配置

### 消息验证

```python
# receive.py 自动验证企业微信签名
# 确保 .env 中 TOKEN 配置正确
```

### 访问控制

```bash
# Cloudflare Zero Trust 配置 IP 白名单
# 仅允许企业微信服务器访问
```

### 数据加密

```python
# 企业微信消息使用 AES-256-CBC 加密
# receive.py 自动解密（需实现 WXBizMsgCrypt）
```

---

## 📞 相关资源

- [企业微信开发文档](https://developer.work.weixin.qq.com/document)
- [企业微信 API 调试工具](https://work.weixin.qq.com/api/devtools)
- [Cloudflare Tunnel 文档](https://developers.cloudflare.com/cloudflare-one/)
- [OpenClaw 文档](https://docs.openclaw.ai)

---

**开始使用吧！** 💬
