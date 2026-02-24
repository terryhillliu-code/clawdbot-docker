---
name: dingtalk-push
description: 钉钉机器人消息推送 - 向钉钉群发送文本或 Markdown 消息。使用此技能可以将文本或 Markdown 格式的消息发送到钉钉群聊。
metadata: { "openclaw": { "emoji": "🔔" } }
---

# 钉钉机器人消息推送

## 描述
此技能用于通过钉钉机器人向指定的钉钉群发送文本或 Markdown 消息。

## 触发方式
当用户需要向钉钉群发送通知、提醒或报告时使用。例如："发送消息到钉钉群", "推送 Markdown 消息到钉钉", "把这个报告发到钉钉"。

## 使用方法

### 前置条件
确保您的钉钉机器人已配置好，并且您拥有机器人的 Webhook 地址。

### 发送文本消息
`python3 /root/workspace/skills/dingtalk-push/dingtalk.py text "您的文本内容"`

- 参数 `text`：指定消息类型为文本。
- `您的文本内容`：要发送的文本消息。

### 发送 Markdown 消息
`python3 /root/workspace/skills/dingtalk-push/dingtalk.py markdown "您的Markdown标题" "您的Markdown正文"`

- 参数 `markdown`：指定消息类型为 Markdown。
- `您的Markdown标题`：Markdown 消息的标题。
- `您的Markdown正文`：Markdown 格式的消息内容。

## 示例
- 发送一条简单的文本消息：
  `python3 /root/workspace/skills/dingtalk-push/dingtalk.py text "这是一个测试文本消息"`

- 发送一条包含标题和内容的 Markdown 消息：
  `python3 /root/workspace/skills/dingtalk-push/dingtalk.py markdown "每日报告" "# 每日报告\n\n今日销售额：**100万**\n\n- 任务A：已完成\n- 任务B：进行中"`
