import os
from pathlib import Path

# ===== 项目路径 =====
# 优先读环境变量，默认为项目根下的 data/ 目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", str(PROJECT_ROOT / "data")))
IMAGE_DIR = DATA_DIR / "images"
DB_PATH = DATA_DIR / "emotion.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2MB

# ===== Anthropic API 配置 =====
ANTHROPIC_BASE_URL = os.environ.get("ANTHROPIC_BASE_URL", "https://api.example.com/v1")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

# ===== 温度等参数 =====
LLM_TEMPERATURE = 0.8
LLM_MAX_TOKENS = 1024

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))