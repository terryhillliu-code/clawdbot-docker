---
name: dingtalk-notify
description: 发送消息到钉钉群。当用户说"发钉钉"、"钉钉通知"、"通知钉钉"、"发送到钉钉"时，使用此技能。
---

# 钉钉通知 Skill

## 触发条件

当用户请求发送钉钉消息时使用，包括：
- "发钉钉消息 xxx"
- "钉钉通知 xxx"
- "通知钉钉 xxx"
- "发送到钉钉 xxx"

## 使用方法

执行以下命令发送消息：

/root/.clawdbot/agents/main/agent/skills/dingtalk-notify/send.sh "消息内容"

## 示例

用户："发钉钉消息 任务完成"
执行：/root/.clawdbot/agents/main/agent/skills/dingtalk-notify/send.sh "任务完成"

用户："钉钉通知 视频已下载"
执行：/root/.clawdbot/agents/main/agent/skills/dingtalk-notify/send.sh "视频已下载"

## 注意

- 返回 {"errcode":0,"errmsg":"ok"} 表示发送成功
- 消息内容用引号包裹
