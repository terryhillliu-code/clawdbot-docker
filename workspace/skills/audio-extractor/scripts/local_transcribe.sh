#!/bin/bash

# --- 配置区 ---
# 请将下面的路径修改为你真实的 venv 路径
VENV_PATH="/Users/liufang/path/to/your/venv/bin/activate" 
OUT_DIR="/Users/liufang/Documents/video out"

# 1. 激活虚拟环境
source "$VENV_PATH"

# 2. 遍历目录下所有的 mp3 文件
cd "$OUT_DIR"
for file in *.mp3; do
    # 检查是否已经存在对应的 txt 文件，防止重复转录
    filename="${file%.*}"
    if [ ! -f "${filename}.txt" ]; then
        echo "🚀 发现新音频: $file，正在启动 Whisper 转录..."
        whisper "$file" --model base --language Chinese --output_dir .
        echo "✅ $file 转录完成！"
    else
        echo "⏭️  跳过: $file (已存在转录文本)"
    fi
done

echo "🎉 所有任务处理完毕！"
