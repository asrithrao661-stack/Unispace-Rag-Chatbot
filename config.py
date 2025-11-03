"""
Configuration file for RAG system
Loads secrets from .env and settings from prompts.yaml
"""

import os
from dotenv import load_dotenv
import yaml

# Load environment variables from .env
load_dotenv()

# ============ AZURE CREDENTIALS (from .env) ============

# Azure AI Search
SEARCH_ENDPOINT = os.getenv("SEARCH_ENDPOINT")
SEARCH_API_KEY = os.getenv("SEARCH_API_KEY")
SEARCH_INDEX_NAME = os.getenv("SEARCH_INDEX_NAME")
SEARCH_API_VERSION = "2024-07-01"

# Azure OpenAI
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
CHAT_DEPLOYMENT_NAME = os.getenv("CHAT_DEPLOYMENT_NAME")
CHAT_API_VERSION = "2024-12-01-preview"

# Azure Storage
STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
STORAGE_ACCOUNT_KEY = os.getenv("STORAGE_ACCOUNT_KEY")
STORAGE_CONTAINER = os.getenv("STORAGE_CONTAINER")
STORAGE_IMAGE_CONTAINER = os.getenv("STORAGE_IMAGE_CONTAINER")

# ============ RAG SETTINGS (from prompts.yaml) ============

# Load prompts and settings from YAML
def load_config():
    """Load configuration from prompts.yaml"""
    try:
        with open("prompts.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print("  prompts.yaml not found, using defaults")
        return {}
    except Exception as e:
        print(f"  Error loading prompts.yaml: {e}")
        return {}

yaml_config = load_config()

# RAG Settings
settings = yaml_config.get("settings", {})
TOP_K_TEXT = settings.get("top_k_text", 5)
TOP_K_IMAGES = settings.get("top_k_images", 10)
MAX_CONTEXT_CHARS = settings.get("max_context_chars", 8000)
SAS_EXPIRY_HOURS = settings.get("sas_expiry_hours", 1)
LLM_MAX_TOKENS = settings.get("llm_max_tokens", 1500)
LLM_TEMPERATURE = settings.get("llm_temperature", 0.3)

# Prompts
PROMPTS = yaml_config.get("prompts", {})

# ============ VALIDATION ============

def validate_config():
    """Check if all required credentials are set"""
    required = {
        "SEARCH_API_KEY": SEARCH_API_KEY,
        "AZURE_OPENAI_KEY": AZURE_OPENAI_KEY,
        "STORAGE_ACCOUNT_KEY": STORAGE_ACCOUNT_KEY
    }
    
    missing = [name for name, value in required.items() if not value]
    
    if missing:
        print(f"\n Missing credentials in .env file:")
        for name in missing:
            print(f"   • {name}")
        print("\nPlease create a .env file with these credentials.\n")
        return False
    
    return True