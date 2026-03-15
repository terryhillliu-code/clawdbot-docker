#!/usr/bin/env python3
"""Whisper 模型预热 - 容器启动时运行"""
import sys
print("🔥 预热 Whisper 模型...")
try:
    from faster_whisper import WhisperModel
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    print("✅ Whisper tiny 模型已加载到内存")
except Exception as e:
    print(f"❌ 预热失败: {e}", file=sys.stderr)
    sys.exit(1)
