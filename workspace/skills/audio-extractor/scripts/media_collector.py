import sys
import os
import subprocess

def collect_media(url, base_dir):
    # 建立视频存储子目录
    video_dir = os.path.join(base_dir, "videos")
    os.makedirs(video_dir, exist_ok=True)
    
    print(f"🎬 启动全量采集模式: {url}")
    
    # 下载最高画质视频 (mp4)
    # 增加 --merge-output-format mp4 确保兼容性
    video_template = os.path.join(video_dir, "%(title)s.%(ext)s")
    
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "-o", video_template,
        url
    ]
    
    try:
        # 如果是抖音，这里可能仍需借用你的本地 Cookie (后面我会提供本地运行版)
        subprocess.run(cmd, check=True)
        print(f"✅ 视频已保存至: {video_dir}")
        
        # 记录任务，供宿主机抽帧和转录使用
        with open(os.path.join(base_dir, "new_media_tasks.log"), "a") as f:
            f.write(f"VIDEO_DOWNLOADED|{url}\n")
            
    except Exception as e:
        print(f"❌ 采集失败: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    collect_media(sys.argv[1], "/root/video_out")
