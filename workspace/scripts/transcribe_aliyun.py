#!/usr/bin/env python3
"""阿里云 Paraformer 语音识别"""
import sys
import os
import subprocess
import base64
import json

def main():
    if len(sys.argv) < 2:
        print("用法: transcribe_aliyun.py <音频文件>", file=sys.stderr)
        sys.exit(1)
    
    audio_path = sys.argv[1]
    
    # 转换为 wav（阿里云需要）
    wav_path = audio_path + ".wav"
    subprocess.run([
        "ffmpeg", "-i", audio_path, "-ar", "16000", "-ac", "1", "-y", wav_path
    ], capture_output=True, timeout=30)
    
    # 读取 API Key
    api_key = os.environ.get("DASHSCOPE_API_KEY", "")
    if not api_key:
        env_file = "/root/workspace/secrets/.env"
        if os.path.exists(env_file):
            with open(env_file) as f:
                for line in f:
                    if line.startswith("DASHSCOPE_API_KEY="):
                        api_key = line.split("=", 1)[1].strip().strip("\"'")
    
    if not api_key:
        # 回退到本地 whisper
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(wav_path, language="zh", vad_filter=True)
        text = " ".join([seg.text.strip() for seg in segments])
        print(text)
        return
    
    # 调用阿里云
    import httpx
    with open(wav_path, "rb") as f:
        audio_data = base64.b64encode(f.read()).decode()
    
    try:
        resp = httpx.post(
            "https://dashscope.aliyuncs.com/api/v1/services/audio/asr/recognition",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "paraformer-realtime-v2",
                "input": {
                    "format": "wav",
                    "sample_rate": 16000,
                    "data": audio_data
                }
            },
            timeout=30
        )
        
        if resp.status_code == 200:
            data = resp.json()
            text = data.get("output", {}).get("text", "")
            if text:
                print(text)
                return
    except Exception as e:
        pass
    
    # API 失败，回退到本地
    from faster_whisper import WhisperModel
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(wav_path, language="zh", vad_filter=True)
    text = " ".join([seg.text.strip() for seg in segments])
    print(text)
    
    # 清理
    if os.path.exists(wav_path):
        os.remove(wav_path)

if __name__ == "__main__":
    main()
