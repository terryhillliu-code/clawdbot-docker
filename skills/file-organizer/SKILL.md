---
name: file-organizer
description: 自动整理下载目录，按类型归档，清理临时文件
metadata: { "openclaw": { "emoji": "🗂️" } }
---

# 文件整理/下载目录管家

当用户说"整理下载目录"、"清理临时文件"、"文件统计"时使用此技能。

## 使用方法

### 查看下载目录统计
python3 /root/workspace/skills/file-organizer/organizer.py stats
##按类型整理文件（预览，不实际移动）
python3 /root/workspace/skills/file-organizer/organizer.py organize --dry-run
##按类型整理文件（实际执行）
python3 /root/workspace/skills/file-organizer/organizer.py organize
##清理临时文件（预览）
python3 /root/workspace/skills/file-organizer/organizer.py clean --dry-run
##清理临时文件（实际执行）
python3 /root/workspace/skills/file-organizer/organizer.py clean
##查找大文件
python3 /root/workspace/skills/file-organizer/organizer.py big --top 10
##查找重复文件
python3 /root/workspace/skills/file-organizer/organizer.py duplicates
##整理规则
文档类(pdf/doc/txt/md) → documents/
图片类(jpg/png/gif/webp) → images/
视频类(mp4/mkv/avi) → videos/
音频类(mp3/wav/flac) → audio/
压缩包(zip/tar/gz) → archives/
代码(py/js/ts/sh) → code/
安全机制
默认 --dry-run 预览，不会误删
清理只删 .tmp/.log/缓存文件，不删用户文件
