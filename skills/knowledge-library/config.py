import os
BASE_DIR = "/root/downloads/knowledge-library"
ORIGINALS_DIR = os.path.join(BASE_DIR, "originals")
TEXTS_DIR = os.path.join(BASE_DIR, "texts")
CHROMADB_DIR = os.path.join(BASE_DIR, "chromadb")
NOTES_DIR = os.path.join(BASE_DIR, "notes")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
DB_PATH = os.path.join(BASE_DIR, "library.db")
for d in [BASE_DIR, ORIGINALS_DIR, TEXTS_DIR, CHROMADB_DIR, NOTES_DIR, EXPORTS_DIR]:
    os.makedirs(d, exist_ok=True)

# Embedding 用 DashScope 按量（很便宜）
EMBEDDING_API_KEY = "sk-70d377bd717b4f8abe405bff72427147"
EMBEDDING_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
EMBEDDING_MODEL = "text-embedding-v3"
EMBEDDING_DIMENSION = 1024

# LLM 用 Coding Plan 包月
LLM_API_KEY = "sk-sp-d8982e37bfa24ea086b039bb343aeac1"
LLM_BASE_URL = "https://coding.dashscope.aliyuncs.com/v1"
LLM_MODEL = "qwen3.5-plus"

# 兼容旧代码
DASHSCOPE_API_KEY = EMBEDDING_API_KEY

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
MIN_CHUNK_SIZE = 100
DEFAULT_COLLECTION = "knowledge_base"
