# Agente EVA v6.2 (Valor Económico Agregado)

Sistema de evaluación empresarial experto desplegado para **macOS**. 
Este proyecto impone una **separación estricta, absoluta y verificable** en código entre:
1. **Cálculo Financiero Determinístico:** Ejecutado exclusivamente por herramientas Python estandarizadas (100% libre de alucinaciones).
2. **Interpretación Cualitativa Analítica:** Consolidada por Modelos de Lenguaje Local (LLMs) ejecutados en paralelo.

## 🛠️ Requisitos de Hardware y Sistema
- **Plataforma:** macOS con Apple Silicon (M1, M2, M3...).
- **Memoria:** Mínimo **16 GB de RAM Unificada**.
- **Python:** Versión `3.11.x` o `3.12.x` (Preferiblemente instalado vía `pyenv`).
- **Motor LLM:** `Ollama` instalado y corriendo a nivel sistema operativo. Modelos recomendados con cuantización de **4-bit** (ej. *Mistral* o *Llama 3*) para agilidad de cómputo en memoria.

## 🚀 Instalación y Despliegue Local (Terminal macOS)

> [!WARNING]  
> **ADVERTENCIA DE SEGURIDAD PARA CONTROL DE VERSIONES:**
> ANTES DE HACER EL PRIMER COMMIT a Github (o cualquier repo externo), es vital asegurar que el archivo `.gitignore` proteja:
> - Toda base de datos `*.db` o `*.sqlite3`
> - Archivos de variables de entorno `.env`
> - Archivos en directorios de caché `__pycache__/`
>
> Las evaluaciones contienen datos financieros críticos que jamás deben exponerse en la nube de repositorios. 

Ejecuta manualmente esta secuencia en tu Terminal:

```bash
# 1. Configuración de repositorio local (sin usar la GUI del IDE)
git init
git add .
git commit -m "Initial commit de protección local de Agente EVA"

# *(Posteriormente, cuando configures un origen)*
# git remote add origin <URL>
# git push
```

### Configuración del Entorno Virtual y Dependencias

```bash
# 2. Aprovisionar Python usando el binario 3.11 o 3.12 
python3 -m venv venv
source venv/bin/activate

# 3. Instalación de paquetes y frameworks del grafo
pip install -r requirements.txt
```

### Configuración del Entorno de Ejecución (`.env`)

Es obligatorio configurar el archivo `.env`. Copia la plantilla y rellena:
```bash
cp .env.example .env
```
Deben existir invariablemente:
- `WACC_DEFAULT`: Si el usuario omite el WACC, el sistema usará `WACC_DEFAULT` (ej. `0.12`). Si este falta en el config, el motor lo asignará al valor de seguridad más agresivo (`0.10`) emitiendo alertas directas en Word e interfaz.
- `CONTEXT_TOKEN_LIMIT`: Límite máximo para truncar data hacia el LLM.

## 🎮 Ejecución

Para iniciar la validación de integridad general:
```bash
python main.py
```

Para encender la plataforma visual completa en Streamlit:
```bash
./start_eva.sh
# o alternativamente: venv/bin/streamlit run eva_agent/frontend/gui.py
```

## 🌱 Modo Demo (Testing y Exhibición)
El sistema incluye un circuito con datos simulados (*Mock Data*) y respuestas de IA estáticas. Esto permite a los desarrolladores y usuarios interactuar con toda la UI, las funciones lógicas, SQLite y generación de archivos DOCX sin que Ollama esté ejecutándose o consumiendo memoria en absoluto.

Actívalo de dos maneras:
- **CLI:** `python main.py --demo`
- **GUI:** Usa el interruptor habilitado en la barra lateral izquierda `Configuración -> Modo Demo (Offline)`.

## 🧪 Pruebas (Test Suite Python QA)
El motor dispone de un ecosistema estricto de control de calidad End-to-End que estresa el flujo de LangGraph para comprobar el manejo de capitales negativos y fallas de entorno.

Ejecútalo mediante:
```bash
pytest eva_agent/tests/test_e2e_scenarios.py -v
```

## 📋 Pendientes Reales para la Siguiente Iteración (Producción)
- **Despliegue Multi-Container:** Orquestación formal usando `docker-compose.yml` desvinculando la base a una imagen PostgreSQL y Ollama a nivel servicio para despliegue en intranets corporativas.
- **Autenticación (AuthZ/AuthN):** Implementar login Oauth2 en Streamlit usando librerías (ej. Supabase) para que las operaciones guardadas asocien un ID de usuario a los checks de la base.
- **Validación Avanzada Excel:** Manejo de hojas ocultas y validación de celdas con fórmulas bloqueadas.
