from typing import TypedDict, List, Optional, Any
import json

class AgentState(TypedDict):
    """
    Contrato único de estado del Agente EVA v6.2 para LangGraph.
    Define todos los campos necesarios para la trazabilidad y persistencia.
    """
    # Categoría 1 — Entrada del usuario
    empresa: str
    periodo: str
    observaciones_usuario: Optional[str]
    archivos_entrada: List[str]
    modo_carga: Optional[str]  # 'un_archivo_dos_hojas' | 'dos_archivos_separados'
    wacc_valor: Optional[float]
    wacc_fuente: Optional[str]  # 'usuario' | 'env' | 'defecto_seguridad'
    wacc_advertencia: Optional[str]

    # Categoría 2 — Lectura y normalización Excel
    datos_crudos_excel: Optional[dict]
    reporte_interpretacion: Optional[dict]
    confirmacion_usuario: bool
    datos_normalizados: Optional[dict]

    # Categoría 3 — Validación y cálculo determinístico
    validacion_datos_minimos: Optional[dict]
    herramienta_eva_ejecutada: bool
    herramienta_eva_errores: Optional[List[str]]
    ebit_calculado: Optional[float]
    nopat_calculado: Optional[float]
    capital_invertido_calculado: Optional[float]
    cargo_capital_calculado: Optional[float]
    resultado_eva_calculado: Optional[float]
    datos_origen_herramienta: Optional[dict]
    metricas_calculadas: Optional[dict]

    # Categoría 4 — Contexto para LLMs
    contexto_analitico: Optional[dict]
    contexto_comprimido: Optional[dict]
    compresion_aplicada: bool
    compresion_detalle: Optional[dict]

    # Categoría 5 — Resultados interpretativos LLM
    evaluacion_llm1: Optional[str]
    evaluacion_llm2: Optional[str]
    critica_llm1_sobre_llm2: Optional[str]
    critica_llm2_sobre_llm1: Optional[str]
    consolidacion_llm3: Optional[dict]

    # Categoría 6 — Salidas y trazabilidad
    visuales_generados: List[str]
    ruta_word: Optional[str]
    _temp_word_path: Optional[str]
    rotaciones_memoria_log: List[dict]
    estado_etapas: dict
    errores: List[str]
    checkpoint_etapa: Optional[str]

def init_state() -> AgentState:
    """
    Inicializa el estado con valores por defecto seguros.
    """
    return {
        "empresa": "",
        "periodo": "",
        "observaciones_usuario": None,
        "archivos_entrada": [],
        "modo_carga": None,
        "wacc_valor": None,
        "wacc_fuente": None,
        "wacc_advertencia": None,
        "datos_crudos_excel": None,
        "reporte_interpretacion": None,
        "confirmacion_usuario": False,
        "datos_normalizados": None,
        "validacion_datos_minimos": None,
        "herramienta_eva_ejecutada": False,
        "herramienta_eva_errores": [],
        "ebit_calculado": None,
        "nopat_calculado": None,
        "capital_invertido_calculado": None,
        "cargo_capital_calculado": None,
        "resultado_eva_calculado": None,
        "datos_origen_herramienta": None,
        "metricas_calculadas": None,
        "contexto_analitico": None,
        "contexto_comprimido": None,
        "compresion_aplicada": False,
        "compresion_detalle": None,
        "evaluacion_llm1": None,
        "evaluacion_llm2": None,
        "critica_llm1_sobre_llm2": None,
        "critica_llm2_sobre_llm1": None,
        "consolidacion_llm3": None,
        "visuales_generados": [],
        "ruta_word": None,
        "_temp_word_path": None,
        "rotaciones_memoria_log": [],
        "estado_etapas": {},
        "errores": [],
        "checkpoint_etapa": None
    }

def update_etapa(state: AgentState, nombre_etapa: str, status: str) -> AgentState:
    """
    Actualiza el seguimiento de etapas del grafo.
    """
    state["estado_etapas"][nombre_etapa] = status
    state["checkpoint_etapa"] = nombre_etapa
    return state

def validate_state(state: AgentState) -> List[str]:
    """
    Realiza validaciones de consistencia en el estado.
    """
    issues = []
    if state["herramienta_eva_ejecutada"] and state["resultado_eva_calculado"] is None:
        issues.append("Error de consistencia: herramienta_eva_ejecutada es True pero resultado_eva_calculado es None.")
    return issues

def serialize_state(state: AgentState) -> str:
    """
    Convierte el estado a una cadena JSON para persistencia.
    """
    # Validar antes de serializar
    validation_errors = validate_state(state)
    if validation_errors:
        state["errores"].extend(validation_errors)
        
    return json.dumps(state, ensure_ascii=False, indent=2)

def deserialize_state(json_str: str) -> AgentState:
    """
    Reconstruye el estado desde una cadena JSON.
    """
    data = json.loads(json_str)
    # Aseguramos que el TypedDict tenga la estructura correcta (casting implícito)
    return AgentState(**data)
