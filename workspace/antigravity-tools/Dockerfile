# Antigravity Tools - Production Docker Image
# 镜像固化：所有模型和依赖在 Build 阶段预下载，运行时完全离线

FROM python:3.11-slim-bookworm

LABEL maintainer="Antigravity Tools"
LABEL version="1.0.0"
LABEL description="Antigravity Tools with pre-downloaded models for offline operation"

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SENTENCE_TRANSFORMERS_HOME=/app/models/sentence-transformers \
    HF_HOME=/app/models/huggingface \
    TRANSFORMERS_OFFLINE=1 \
    SENTENCE_TRANSFORMERS_OFFLINE=1

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# 创建模型目录
RUN mkdir -p ${SENTENCE_TRANSFORMERS_HOME} ${HF_HOME}

# 复制 requirements.txt
COPY requirements.txt .

# 安装 Python 依赖（带重试逻辑）
RUN pip install --no-cache-dir -r requirements.txt || \
    (echo "⚠️ 第一次安装失败，重试..." && sleep 5 && pip install --no-cache-dir -r requirements.txt) || \
    (echo "⚠️ 第二次安装失败，再次重试..." && sleep 10 && pip install --no-cache-dir --retries 5 --timeout 30 -r requirements.txt)

# 复制模型下载脚本
COPY scripts/download_models.py .

# 在 Build 阶段预下载模型（核心：paraphrase-multilingual-MiniLM-L12-v2）
RUN python download_models.py || \
    (echo "⚠️ 模型下载失败，重试..." && sleep 5 && python download_models.py) || \
    (echo "⚠️ 第二次下载失败，再次重试..." && sleep 10 && python download_models.py)

# 验证模型已下载
RUN python -c "from sentence_transformers import SentenceTransformer; model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2'); print('✅ 模型验证成功')"

# 复制应用代码
COPY src/ ./src/
COPY config/ ./config/

# 设置模型目录权限
RUN chmod -R 755 /app/models

# 暴露端口
EXPOSE 8045

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8045/health || exit 1

# 启动命令
CMD ["python", "src/main.py"]
