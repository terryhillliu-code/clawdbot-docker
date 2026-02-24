import sys
import os
import subprocess
import time

def run_full_pipeline(url, base_dir):
    os.makedirs(base_dir, exist_ok=True)
    
    # 1. 提取音频
    print(f"📡 正在下载音频: {url}")
    temp_id = str(int(time.time()))
    audio_template = os.path.join(base_dir, f"audio_{temp_id}.%(ext)s")
    
    try:
        # 获取标题
        title_cmd = ["yt-dlp", "--get-title", url]
        title = subprocess.check_output(title_cmd).decode('utf-8').strip()
        safe_title = "".join([c for c in title if c.isalnum() or c in (' ', '_', '-')]).strip()
        
        dl_cmd = ["yt-dlp", "-x", "--audio-format", "mp3", "-o", audio_template, url]
        subprocess.run(dl_cmd, check=True)
        
        final_audio = os.path.join(base_dir, f"{safe_title}.mp3")
        os.rename(os.path.join(base_dir, f"audio_{temp_id}.mp3"), final_audio)
        
        # 2. 调用容器内 Whisper 转录
        print(f"🤖 正在进行 ASR 转录...")
        ts_cmd = ["whisper", final_audio, "--model", "base", "--language", "Chinese", "--output_dir", base_dir]
        subprocess.run(ts_cmd, check=True)
        
        # 3. 结果反馈
        txt_path = os.path.join(base_dir, f"{safe_title}.txt")
        if os.path.exists(txt_path):
            print(f"✅ 转录完成！正在准备发送给 LLM 进行总结...")
            print(f"TASK_COMPLETE|{safe_title}|{txt_path}") # 这是一个信号，让我知道该总结了
        
    except Exception as e:
        print(f"❌ 运行出错: {e}")

if __name__ == "__main__":
    run_full_pipeline(sys.argv[1], "/root/video_out")
