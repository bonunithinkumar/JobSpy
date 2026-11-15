import os
from dotenv import load_dotenv

load_dotenv()

# AI Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

# Apify Configuration
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/jobspy.db")

# CORS Configuration
_raw_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173")
ALLOWED_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

# Ensure data directory exists
os.makedirs("data", exist_ok=True)
os.makedirs("data/uploads", exist_ok=True)
