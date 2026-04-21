import os
import json
from datetime import datetime
from eva_agent.app.state.state import AgentState, update_etapa
from eva_agent.app.services.ollama_service import OllamaService, MockOllamaService
from eva_agent.config import settings

# Determinar si usar mock (por ejemplo, si no hay OLLAMA_URL real)
USE_MOCK = os.getenv("LLM_USE_MOCK", "false").lower() == "true"
ollama = MockOllamaService() if USE_MOCK else OllamaService()

def _load_prompt(filename: str, context: dict) -> str:
    """Carga un template y reemplaza marcadores {{ key }}."""
    path = os.path.join(settings.PROMPTS_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        template = f.read()
    
    # Reemplazo simple (se podría usar Jinja2 si estuviera instalado, 
    # pero usamos un método robusto para evitar fallos por caracteres especiales)
    for key, value in context.items():
        placeholder = "{{" + f" {key} " + "}}"
        template = template.replace(placeholder, str(value))
        # También sin espacios
        placeholder2 = "{{" + key + "}}"
        template = template.replace(placeholder2, str(value))
    return template

def _log_rotation(state: AgentState, model: str):
    """Registra la rotación de memoria en el estado."""
    if "rotaciones_memoria_log" not in state:
        state["rotaciones_memoria_log"] = []
    
    state["rotaciones_memoria_log"].append({
        "timestamp": datetime.now().isoformat(),
        "modelo_liberado": model,
        "status": "OK"
    })

def node_contexto_analitico(state: AgentState):
    """Ensambla el paquete de contexto completo para los LLMs."""
    # Preparamos un string resumido de ratios para el prompt
    ratios_str = "\n".join([f"- {k}: {v}" for k, v in state.get("ratios", {}).items()])
    advertencias = "\n".join(state.get("errores", []))
    
    state["contexto_analitico"] = {
        "empresa": state.get("empresa"),
        "periodo": state.get("periodo"),
        "ventas_totales": state.get("datos_normalizados", {}).get("income_statement", {}).get("ventas_totales"),
        "ebit": state.get("ebit_calculado"),
        "nopat": state.get("nopat_calculado"),
        "capital_invertido": state.get("capital_invertido_calculado"),
        "wacc": state.get("wacc_valor"),
        "wacc_fuente": state.get("wacc_fuente"),
        "cargo_capital": state.get("cargo_capital_calculado"),
        "resultado_eva": state.get("resultado_eva_calculado"),
        "ratios": ratios_str,
        "advertencias": advertencias,
        "compresion": False
    }
    return update_etapa(state, "node_contexto_analitico", "COMPLETADO")

from eva_agent.app.services.context_compressor import ContextCompressor

def node_compresion_contexto(state: AgentState):
    """Verifica la ventana de contexto y comprime los datos si es necesario."""
    compressor = ContextCompressor()
    
    # Aplicar compresión al contexto preparado en el nodo anterior
    contexto_original = state.get("contexto_analitico", {})
    contexto_comprimido_val, aplicada, detalle = compressor.compress(contexto_original)
    
    # Actualizar estado
    state["contexto_comprimido"] = contexto_comprimido_val
    state["compresion_aplicada"] = aplicada
    state["compresion_detalle"] = detalle
    
    # Si se aplicó compresión, actualizamos el campo 'compresion' en el objeto comprimido
    if aplicada:
        state["contexto_comprimido"]["compresion"] = True

    return update_etapa(state, "node_compresion_contexto", "COMPLETADO")

def node_llm1_evaluacion(state: AgentState):
    """Llama3:8b - Primer evaluador independiente."""
    model = os.getenv("LLM_MODEL_1", "llama3:8b-instruct-q4_K_M")
    # Usamos el contexto comprimido si existe, si no el analítico
    ctx = state.get("contexto_comprimido") or state.get("contexto_analitico")
    prompt = _load_prompt("evaluacion.txt", ctx)
    
    response = ollama.generate(model, prompt)
    state["evaluacion_llm1"] = response
    
    # Rotación de memoria
    ollama.rotate_memory(model)
    _log_rotation(state, model)
    
    return update_etapa(state, "node_llm1_evaluacion", "COMPLETADO")

def node_llm2_evaluacion(state: AgentState):
    """Mistral:7b - Segundo evaluador independiente."""
    model = os.getenv("LLM_MODEL_2", "mistral:7b-instruct-q4_K_M")
    ctx = state.get("contexto_comprimido") or state.get("contexto_analitico")
    prompt = _load_prompt("evaluacion.txt", ctx)
    
    response = ollama.generate(model, prompt)
    state["evaluacion_llm2"] = response
    
    # Rotación de memoria
    ollama.rotate_memory(model)
    _log_rotation(state, model)
    
    return update_etapa(state, "node_llm2_evaluacion", "COMPLETADO")

def node_critica_llm1(state: AgentState):
    """Llama3:8b - Crítica de LLM1 a LLM2."""
    model = os.getenv("LLM_MODEL_1", "llama3:8b-instruct-q4_K_M")
    ctx = (state.get("contexto_comprimido") or state.get("contexto_analitico")).copy()
    ctx["evaluacion_otro_llm"] = state["evaluacion_llm2"]
    
    prompt = _load_prompt("critica.txt", ctx)
    response = ollama.generate(model, prompt)
    state["critica_llm1_sobre_llm2"] = response
    
    ollama.rotate_memory(model)
    _log_rotation(state, model)
    return update_etapa(state, "node_critica_llm1", "COMPLETADO")

def node_critica_llm2(state: AgentState):
    """Mistral:7b - Crítica de LLM2 a LLM1."""
    model = os.getenv("LLM_MODEL_2", "mistral:7b-instruct-q4_K_M")
    ctx = (state.get("contexto_comprimido") or state.get("contexto_analitico")).copy()
    ctx["evaluacion_otro_llm"] = state["evaluacion_llm1"]
    
    prompt = _load_prompt("critica.txt", ctx)
    response = ollama.generate(model, prompt)
    state["critica_llm2_sobre_llm1"] = response
    
    ollama.rotate_memory(model)
    _log_rotation(state, model)
    return update_etapa(state, "node_critica_llm2", "COMPLETADO")

def node_consolidacion_llm3(state: AgentState):
    """Gemma2:9b - Consolidador Final (Salida JSON)."""
    model = os.getenv("LLM_MODEL_3", "gemma2:9b-instruct-q4_K_M")
    ctx = (state.get("contexto_comprimido") or state.get("contexto_analitico")).copy()
    ctx.update({
        "evaluacion_llm1": state["evaluacion_llm1"],
        "evaluacion_llm2": state["evaluacion_llm2"],
        "critica_1_a_2": state["critica_llm1_sobre_llm2"],
        "critica_2_a_1": state["critica_llm2_sobre_llm1"]
    })
    
    prompt = _load_prompt("consolidacion.txt", ctx)
    response = ollama.generate(model, prompt, format_json=True)
    
    try:
        # Validamos que sea JSON puro
        state["consolidacion_llm3"] = json.loads(response)
    except:
        # Fallback: registrar como error de formato pero conservar texto
        state["consolidacion_llm3"] = {"raw_error": "Error formato JSON", "content": response}
    
    ollama.rotate_memory(model)
    _log_rotation(state, model)
    return update_etapa(state, "node_consolidacion_llm3", "COMPLETADO")
