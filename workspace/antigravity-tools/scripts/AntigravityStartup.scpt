-- Antigravity Tools - AppleScript 启动器
-- 可用于创建 macOS 快捷指令或添加到登录项

tell application "Terminal"
    activate
    do script "cd /path/to/antigravity-tools && ./scripts/macos-startup.sh"
end tell

-- 等待服务启动
delay 15

-- 验证端口是否可用
tell application "Terminal"
    do script "lsof -i :8045"
end tell

-- 可选：在浏览器中打开
-- tell application "Safari"
--     activate
--     open location "http://localhost:8045"
-- end tell
