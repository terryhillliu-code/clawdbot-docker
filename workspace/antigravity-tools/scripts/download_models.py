#!/usr/bin/env python3
"""
模型预下载脚本 - 在 Docker Build 阶段执行
确保所有模型在容器运行前已下载到本地
"""

import os
import sys
import time
from pathlib import Path

def download_with_retry(func, description, max_retries=3):
    """带重试的下载函数"""
    retries = 0
    delay = 5
    
    while retries < max_retries:
        try:
            print(f"🔄 开始下载：{description} (尝试 {retries + 1}/{max_retries})")
            func()
            print(f"✅ 下载成功：{description}")
            return True
        except Exception as e:
            retries += 1
            if retries < max_retries:
                print(f"⚠️ 下载失败：{description} - {e}")
                print(f"   {delay}秒后重试...")
                time.sleep(delay)
                delay *= 2  # 指数退避
            else:
                print(f"❌ 下载失败：{description} - 已达最大重试次数")
                return False
    
    return False

def download_sentence_transformers():
    """下载 Sentence Transformers 模型"""
    from sentence_transformers import SentenceTransformer
    
    model_name = "paraphrase-multilingual-MiniLM-L12-v2"
    print(f"📥 下载模型：{model_name}")
    
    # 设置离线模式环境变量
    os.environ['SENTENCE_TRANSFORMERS_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    
    # 下载并加载模型（这会触发实际下载）
    model = SentenceTransformer(model_name)
    
    # 验证模型
    test_embedding = model.encode("测试文本")
    print(f"   模型维度：{test_embedding.shape}")
    
    return True

def download_additional_models():
    """下载其他可能需要的模型"""
    # 这里可以添加其他模型
    pass

def verify_models():
    """验证所有模型已正确下载"""
    from sentence_transformers import SentenceTransformer
    
    print("🔍 验证模型...")
    
    try:
        # 强制离线模式加载
        os.environ['SENTENCE_TRANSFORMERS_OFFLINE'] = '1'
        model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        print("✅ 模型验证成功 - 可离线运行")
        return True
    except Exception as e:
        print(f"❌ 模型验证失败：{e}")
        return False

def main():
    print("=" * 60)
    print("🚀 Antigravity Tools - 模型预下载脚本")
    print("=" * 60)
    
    # 创建模型目录
    model_dir = Path("/app/models")
    model_dir.mkdir(parents=True, exist_ok=True)
    print(f"📁 模型目录：{model_dir}")
    
    # 下载主模型
    success = download_with_retry(
        download_sentence_transformers,
        "paraphrase-multilingual-MiniLM-L12-v2"
    )
    
    if not success:
        print("\n❌ 模型下载失败，构建将无法继续")
        sys.exit(1)
    
    # 下载其他模型（如果有）
    # download_additional_models()
    
    # 验证
    if not verify_models():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ 所有模型下载完成!")
    print("=" * 60)
    
    # 显示模型信息
    import subprocess
    result = subprocess.run(['du', '-sh', '/app/models'], capture_output=True, text=True)
    print(f"📦 模型总大小：{result.stdout.strip()}")

if __name__ == "__main__":
    main()
