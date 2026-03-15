"""
Agentic Search システム 設定ファイル
全設定値を一元管理する。
"""

import os
from pathlib import Path

# ── プロジェクトルート ──
BASE_DIR = Path(__file__).resolve().parent

# ── LM Studio 設定 ──
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:1234/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "lm-studio")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen/qwen3.5-9b")

EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", "http://localhost:1234/v1")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "lm-studio")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-bge-m3")

# ── Qdrant 設定 ──
QDRANT_STORAGE_PATH = str(BASE_DIR / "qdrant_storage")
QDRANT_COLLECTION_NAME = "docs"
VECTOR_SIZE = 1024  # bge-m3 の出力次元数

# ── チャンク設定 ──
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# ── ドキュメント設定 ──
DOCS_DIR = str(BASE_DIR / "docs")
SUPPORTED_EXTENSIONS = [".txt", ".md", ".pdf"]

# ── 検索設定 ──
SEARCH_TOP_K = 5

# ── サーバー設定 ──
AGENT_SERVER_HOST = "0.0.0.0"
AGENT_SERVER_PORT = 8000
FILE_DOWNLOAD_BASE_URL = f"http://localhost:{AGENT_SERVER_PORT}/files"
