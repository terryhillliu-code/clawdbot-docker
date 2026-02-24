#!/bin/sh

# pip 全局安装
printf "[global]\nbreak-system-packages = true\n" > /etc/pip.conf

# 统一 workspace
rm -rf /root/.openclaw/workspace 2>/dev/null
ln -sf /root/workspace /root/.openclaw/workspace

# 禁用需要 Brave API 的技能
for f in search-skill; do
  S="/usr/local/lib/node_modules/openclaw/skills/$f/SKILL.md"
  [ -f "$S" ] && mv "$S" "${S}.disabled"
done

# 确保技能目录存在
mkdir -p /root/workspace/skills

# 启动
exec openclaw gateway \
  --raw-stream --raw-stream-path /tmp/raw.jsonl \
  --ws-log full --verbose \
  --allow-unconfigured \
  --bind lan \
  --auth token \
  --token "aoK2fs4tmv7c-cLj0_wiBLwwcHUaF1mV9BOWUWw7uD4"
