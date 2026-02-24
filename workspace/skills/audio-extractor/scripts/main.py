import sys
import os
import subprocess

def download_audio(url, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    print(f"📥 正在从 {url} 提取音频...")
    
    # 仅下载音频并转换为 mp3，不带转录（转录交给宿主机 venv）
    audio_template = os.path.join(out_dir, "%(title)s.%(ext)s")
    cmd = [
        "yt-dlp", 
        "-x", "--audio-format", "mp3", 
        "-o", audio_template, 
        url
    ]
    
    try:
        subprocess.run(cmd, check=True)
        print(f"✅ 音频已下载至: {out_dir}")
        print("💡 请在宿主机运行 local_transcribe.sh 启动转录。")
    except Exception as e:
        print(f"❌ 下载失败: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    # 映射路径：对应宿主机的 /Users/liufang/Documents/video out
    download_audio(sys.argv[1], "/root/video_out")
