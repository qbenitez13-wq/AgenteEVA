import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env si existe
load_dotenv()

class Settings:
    """
    Configuración central del proyecto Agente EVA.
    Maneja la carga de variables de entorno y valores por defecto.
    """
    
    # Rutas base
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
    
    # Ollama
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    LLM_MODEL_1: str = os.getenv("LLM_MODEL_1", "llama3:8b-instruct-q4_K_M")
    LLM_MODEL_2: str = os.getenv("LLM_MODEL_2", "mistral:7b-instruct-q4_K_M")
    LLM_MODEL_3: str = os.getenv("LLM_MODEL_3", "gemma2:9b-instruct-q4_K_M")
    LLM_TIMEOUT_SECONDS: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "300"))
    
    # Financial data
    WACC_DEFAULT: float = float(os.getenv("WACC_DEFAULT", "0.10"))
    
    # Persistence
    DEFAULT_DB_PATH = os.path.join(BASE_DIR, "eva_agent_checkpoints.sqlite3")
    DB_PATH: str = os.getenv("DB_PATH", DEFAULT_DB_PATH)
    
    # Application Info
    APP_NAME: str = "Agente EVA v6.2"
    VERSION: str = "6.2.0"
    
    # Context Constraints
    CONTEXT_TOKEN_LIMIT: int = int(os.getenv("CONTEXT_TOKEN_LIMIT", "8000"))

    # Outputs
    OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
    REPORTS_DIR = os.path.join(BASE_DIR, "reportes")
    TEMP_DIR = os.path.join(BASE_DIR, "temp")

settings = Settings()
