import subprocess
import sys
import json
import shutil
import http.client
import os

def check_python():
    version = sys.version_info
    if version.major == 3 and version.minor >= 11:
        return True, f"Python {version.major}.{version.minor}.{version.micro}"
    else:
        return False, f"Python {version.major}.{version.minor}.{version.micro} (Se requiere 3.11+)"

def check_git():
    try:
        res = subprocess.run(["git", "--version"], capture_output=True, text=True)
        return True, res.stdout.strip()
    except FileNotFoundError:
        return False, "Git no encontrado"

def check_disk():
    total, used, free = shutil.disk_usage("/")
    free_gb = free / (1024**3)
    if free_gb >= 20:
        return True, f"{free_gb:.2f} GB libres"
    else:
        return False, f"{free_gb:.2f} GB libres (Mínimo recomendado 20 GB)"

def check_ollama():
    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=5)
        conn.request("GET", "/api/tags")
        resp = conn.getresponse()
        if resp.status == 200:
            data = json.loads(resp.read().decode())
            return True, data.get("models", [])
        return False, f"Error API: {resp.status}"
    except Exception as e:
        return False, f"Ollama no responde en localhost:11434"

def check_models(installed_models):
    required = [
        "llama3:8b-instruct-q4_K_M",
        "mistral:7b-instruct-q4_K_M",
        "gemma2:9b-instruct-q4_K_M"
    ]
    status = []
    # Normalizamos nombres para comparar
    installed_names = [m['name'] for m in installed_models]
    
    for req in required:
        if req in installed_names:
            status.append((True, req))
        else:
            status.append((False, req + " (Faltante)"))
    return status

def verify_rest_api():
    try:
        conn = http.client.HTTPConnection("localhost", 11434, timeout=10)
        # Intentamos con el primer modelo que esté instalado o el requerido
        model_to_test = "mistral:7b-instruct-q4_K_M"
        payload = json.dumps({
            "model": model_to_test,
            "messages": [{"role": "user", "content": "hola"}],
            "stream": False,
            "keep_alive": 0
        })
        conn.request("POST", "/api/chat", payload, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        if resp.status == 200:
            return True, "API responde correctamente con keep_alive: 0"
        return False, f"Error REST API: {resp.status}"
    except Exception as e:
        return False, f"Error REST API: {e}"

def main():
    print("="*60)
    print("REPORTE DE ESTADO DEL ENTORNO - AGENTE EVA")
    print("="*60)
    
    # 1. Python
    py_ok, py_ver = check_python()
    status_py = "[PASS]" if py_ok else "[FAIL]"
    print(f"{status_py} 1. Python 3.11+: {py_ver}")
    if not py_ok:
        print("   -> Tip: Instala con pyenv: pyenv install 3.11.9 && pyenv global 3.11.9")
        print("   -> O usa Homebrew: brew install python@3.11")

    # 2. Ollama
    ollama_ok, ollama_data = check_ollama()
    status_ollama = "[PASS]" if ollama_ok else "[FAIL]"
    print(f"{status_ollama} 2. Ollama corriendo: {'URL: http://localhost:11434' if ollama_ok else ollama_data}")

    # 3. Modelos
    if ollama_ok:
        model_results = check_models(ollama_data)
        for ok, name in model_results:
            status_m = "[PASS]" if ok else "[FAIL]"
            print(f"{status_m} 3. Modelo {name}")
    else:
        print("[FAIL] 3. Modelos: No se pudo verificar (Ollama inactivo)")

    # 4. Git
    git_ok, git_ver = check_git()
    status_git = "[PASS]" if git_ok else "[FAIL]"
    print(f"{status_git} 4. Git instalado: {git_ver}")

    # 5. Espacio en disco
    disk_ok, disk_info = check_disk()
    status_disk = "[PASS]" if disk_ok else "[FAIL]"
    print(f"{status_disk} 5. Espacio en disco (>20GB): {disk_info}")

    # 6. REST API Keep Alive
    if ollama_ok:
        api_ok, api_msg = verify_rest_api()
        status_api = "[PASS]" if api_ok else "[FAIL]"
        print(f"{status_api} 6. Ollama REST (keep_alive=0): {api_msg}")
    else:
        print("[FAIL] 6. Ollama REST: No se pudo verificar")

    print("="*60)
    
    if py_ok and ollama_ok and git_ok and disk_ok:
        print("\nESTADO GLOBAL: LISTO PARA PROMPT 1")
    else:
        print("\nESTADO GLOBAL: PENDIENTE DE AJUSTES")
    print("="*60)

if __name__ == "__main__":
    main()
