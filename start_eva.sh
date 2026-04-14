#!/bin/bash
# Activamos el entorno virtual correcto donde están los paquetes instalados
source eva_agent/venv/bin/activate

# Agregamos la ruta del proyecto para evitar errores de módulos no encontrados
export PYTHONPATH=$(pwd)

# Lanzamos la aplicación usando el streamlit instalado en el entorno aislado
echo "Iniciando Agente EVA v6.2 desde el entorno virtual..."
streamlit run eva_agent/frontend/gui.py
