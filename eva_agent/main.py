import sys
import os
# Asegurar que el directorio raíz está en el path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import settings

import argparse

def verify_environment() -> bool:
    """Verifica el entorno."""
    print(f"--- Iniciando {settings.APP_NAME} ---")
    if sys.version_info < (3, 11):
        print(f"ERROR: Se requiere Python 3.11+. Detectado: {sys.version}")
        return False
    return True

def main():
    parser = argparse.ArgumentParser(description="Agente EVA v6.2 (CLI)")
    parser.add_argument("--demo", action="store_true", help="Inicia la app en modo Demo offline.")
    args = parser.parse_args()
    
    if args.demo:
        print("\n🌱 [MODO DEMO ACTIVADO vía CLI]. Operando en entorno seguro con LLMs Mockeados.")
        os.environ["LLM_USE_MOCK"] = "True"
        
    if not verify_environment():
        sys.exit(1)
        
    print("\nBienvenido al Sistema de Evaluación Financiera EVA.")
    print("Para iniciar la interfaz gráfica, ejecute: streamlit run frontend/gui.py")
    if args.demo:
        print("Si usa scripts, el entorno ha quedado marcado con MOCK.")
    print("-" * 40)

if __name__ == "__main__":
    main()
