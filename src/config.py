import os
from dotenv import load_dotenv

load_dotenv()

REGISTRY_HOST = os.getenv("REGISTRY_HOST", "localhost")
REGISTRY_PORT = int(os.getenv("REGISTRY_PORT", "8000"))
REGISTRY_URL = f"http://{REGISTRY_HOST}:{REGISTRY_PORT}"

# LLM Configuration (Google Gemini)
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.5-flash-lite")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7"))
LLM_ENABLED = os.getenv("LLM_ENABLED", "true").lower() == "true"

LLM_FALLBACK_ENABLED = os.getenv("LLM_FALLBACK_ENABLED", "true").lower() == "true"

AGENT_PORTS = {
    "procurement": 8001,
    "supplier_engine": 8002,
    "supplier_electronics": 8003,
    "supplier_chassis": 8004,
    "logistics": 8005,
    "manufacturer": 8006,
    "retailer": 8007,
}

DEFAULT_TIMEOUT = 30
MESSAGE_RETRY_COUNT = 3
