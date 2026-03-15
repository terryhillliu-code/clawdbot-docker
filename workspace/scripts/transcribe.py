#!/usr/bin/env python3
"""语音转录脚本 - 使用 small 模型提高准确率"""
import sys
import os
import subprocess

def main():
    if len(sys.argv) < 2:
        print("用法: transcribe.py <音频文件>", file=sys.stderr)
        sys.exit(1)
    
    audio_path = sys.argv[1]
    if not os.path.exists(audio_path):
        print(f"文件不存在: {audio_path}", file=sys.stderr)
        sys.exit(1)
    
    # 转换为 wav
    wav_path = audio_path + ".wav"
    result = subprocess.run([
        "ffmpeg", "-i", audio_path, "-ar", "16000", "-ac", "1", "-y", wav_path
    ], capture_output=True, timeout=30)
    
    if result.returncode != 0:
        print(f"格式转换失败", file=sys.stderr)
        sys.exit(1)
    
    # 转录（使用 small 模型，准确率更高）
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(wav_path, language="zh", vad_filter=True)
        text = " ".join([seg.text.strip() for seg in segments])
        print(text)
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)

if __name__ == "__main__":
    main()
