import requests
import json
import time
from typing import Optional, Dict, Any
from eva_agent.config import settings

class OllamaService:
    """
    Cliente para interactuar con la API REST de Ollama.
    Implementa rotación de memoria y gestión de timeouts.
    """

    def __init__(self, base_url: str = settings.OLLAMA_URL):
        self.base_url = base_url
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    def generate(self, model: str, prompt: str, format_json: bool = False, keep_alive: int = 0) -> str:
        """
        Envía una petición de generación al modelo especificado.
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": keep_alive
        }
        
        if format_json:
            payload["format"] = "json"

        # Reintento (1 vez)
        for attempt in range(2):
            try:
                response = requests.post(url, json=payload, timeout=self.timeout)
                response.raise_for_status()
                return response.json().get("response", "")
            except Exception as e:
                if attempt == 0:
                    time.sleep(2)
                    continue
                raise Exception(f"Error fatal invocando a Ollama ({model}): {str(e)}")

    def rotate_memory(self, model: str) -> bool:
        """
        Forza la descarga del modelo de la RAM enviando keep_alive: 0.
        """
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": "",
            "stream": False,
            "keep_alive": 0
        }
        try:
            response = requests.post(url, json=payload, timeout=10)
            return response.status_code == 200
        except:
            return False

# Servicio Mock para pruebas sin servidor Ollama real
class MockOllamaService(OllamaService):
    def generate(self, model: str, prompt: str, format_json: bool = False, keep_alive: int = 0) -> str:
        if format_json:
            return '{"sintesis": "Sintesis mock", "acuerdos": [], "desacuerdos": [], "pendientes": [], "recomendacion": "Ok"}'
        return f"Respuesta mock del modelo {model}."

    def rotate_memory(self, model: str) -> bool:
        return True
