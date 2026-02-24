#!/bin/bash
# Antigravity Tools - macOS 自启动安装脚本
# 自动配置 LaunchAgent 实现开机自启

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_FILE="$PROJECT_ROOT/config/com.antigravity.tools.startup.plist"
PLIST_NAME="com.antigravity.tools.startup.plist"

echo "🚀 Antigravity Tools - macOS 自启动配置"
echo "="

# 检查平台
if [[ "$(uname)" != "Darwin" ]]; then
    echo "❌ 此脚本仅适用于 macOS"
    exit 1
fi

# 创建 LaunchAgents 目录（如果不存在）
mkdir -p "$LAUNCH_AGENTS_DIR"

# 复制并更新 plist 文件
echo "📋 配置 LaunchAgent..."
cp "$PLIST_FILE" "$LAUNCH_AGENTS_DIR/$PLIST_NAME"

# 更新 plist 中的路径
sed -i '' "s|/path/to/antigravity-tools|$PROJECT_ROOT|g" "$LAUNCH_AGENTS_DIR/$PLIST_NAME"

# 加载 LaunchAgent
echo "⚙️ 加载 LaunchAgent..."
launchctl unload "$LAUNCH_AGENTS_DIR/$PLIST_NAME" 2>/dev/null || true
launchctl load "$LAUNCH_AGENTS_DIR/$PLIST_NAME"

# 验证
if launchctl list | grep -q "com.antigravity.tools.startup"; then
    echo "✅ LaunchAgent 已加载"
else
    echo "❌ LaunchAgent 加载失败"
    exit 1
fi

echo ""
echo "🎉 自启动配置完成!"
echo ""
echo "📌 管理命令:"
echo "   卸载：launchctl unload ~/Library/LaunchAgents/$PLIST_NAME"
echo "   加载：launchctl load ~/Library/LaunchAgents/$PLIST_NAME"
echo "   查看：launchctl list | grep antigravity"
echo ""
echo "📝 日志位置:"
echo "   输出：/tmp/antigravity-startup.out"
echo "   错误：/tmp/antigravity-startup.err"
echo ""
echo "🔄 下次重启后自动生效，或手动运行:"
echo "   $PROJECT_ROOT/scripts/macos-startup.sh"
