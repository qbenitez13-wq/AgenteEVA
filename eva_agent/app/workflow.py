from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

from eva_agent.app.state.state import AgentState
from eva_agent.config import settings

# Importación de nodos
from eva_agent.app.nodes.financial_nodes import (
    node_inicio, node_carga_excel, node_inspeccion_estructural,
    node_normalizacion, node_confirmacion_wacc, node_validacion_minimos,
    node_ratios, node_herramienta_eva
)
from eva_agent.app.nodes.analysis_nodes import (
    node_contexto_analitico, node_compresion_contexto, node_llm1_evaluacion,
    node_llm2_evaluacion, node_critica_llm1, node_critica_llm2,
    node_consolidacion_llm3
)
from eva_agent.app.nodes.output_nodes import (
    node_visuales, node_word_tablas, node_word_graficos,
    node_word_ensamblado, node_sqlite, node_resultado_final
)

def should_continue_after_validation(state: AgentState):
    """Decide si el grafo continúa o termina tras la validación."""
    if state.get("errores"):
        return END
    return "node_ratios"

def should_continue_after_eva(state: AgentState):
    """Decide si el grafo continúa tras el cálculo del EVA."""
    if state.get("errores"):
        return END
    return "node_contexto_analitico"

def create_eva_graph():
    """Configura y compila el StateGraph del Agente EVA."""
    workflow = StateGraph(AgentState)

    # 1. Definición de Nodos
    workflow.add_node("node_inicio", node_inicio)
    workflow.add_node("node_carga_excel", node_carga_excel)
    workflow.add_node("node_inspeccion_estructural", node_inspeccion_estructural)
    workflow.add_node("node_normalizacion", node_normalizacion)
    workflow.add_node("node_confirmacion_wacc", node_confirmacion_wacc)
    workflow.add_node("node_validacion_minimos", node_validacion_minimos)
    workflow.add_node("node_ratios", node_ratios)
    workflow.add_node("node_herramienta_eva", node_herramienta_eva)
    workflow.add_node("node_contexto_analitico", node_contexto_analitico)
    workflow.add_node("node_compresion_contexto", node_compresion_contexto)
    workflow.add_node("node_llm1_evaluacion", node_llm1_evaluacion)
    workflow.add_node("node_llm2_evaluacion", node_llm2_evaluacion)
    workflow.add_node("node_critica_llm1", node_critica_llm1)
    workflow.add_node("node_critica_llm2", node_critica_llm2)
    workflow.add_node("node_consolidacion_llm3", node_consolidacion_llm3)
    workflow.add_node("node_visuales", node_visuales)
    workflow.add_node("node_word_tablas", node_word_tablas)
    workflow.add_node("node_word_graficos", node_word_graficos)
    workflow.add_node("node_word_ensamblado", node_word_ensamblado)
    workflow.add_node("node_sqlite", node_sqlite)
    workflow.add_node("node_resultado_final", node_resultado_final)

    # 2. Configuración de Aristas (Edges)
    workflow.set_entry_point("node_inicio")
    workflow.add_edge("node_inicio", "node_carga_excel")
    workflow.add_edge("node_carga_excel", "node_inspeccion_estructural")
    workflow.add_edge("node_inspeccion_estructural", "node_normalizacion")
    workflow.add_edge("node_normalizacion", "node_confirmacion_wacc")
    workflow.add_edge("node_confirmacion_wacc", "node_validacion_minimos")
    
    # Arista condicional tras validación
    workflow.add_conditional_edges(
        "node_validacion_minimos",
        should_continue_after_validation
    )
    
    workflow.add_edge("node_ratios", "node_herramienta_eva")
    
    # Arista condicional tras herramienta EVA
    workflow.add_conditional_edges(
        "node_herramienta_eva",
        should_continue_after_eva
    )
    
    workflow.add_edge("node_contexto_analitico", "node_compresion_contexto")
    workflow.add_edge("node_compresion_contexto", "node_llm1_evaluacion")
    workflow.add_edge("node_llm1_evaluacion", "node_llm2_evaluacion")
    workflow.add_edge("node_llm2_evaluacion", "node_critica_llm1")
    workflow.add_edge("node_critica_llm1", "node_critica_llm2")
    workflow.add_edge("node_critica_llm2", "node_consolidacion_llm3")
    workflow.add_edge("node_consolidacion_llm3", "node_visuales")
    workflow.add_edge("node_visuales", "node_word_tablas")
    workflow.add_edge("node_word_tablas", "node_word_graficos")
    workflow.add_edge("node_word_graficos", "node_word_ensamblado")
    workflow.add_edge("node_word_ensamblado", "node_sqlite")
    workflow.add_edge("node_sqlite", "node_resultado_final")
    workflow.add_edge("node_resultado_final", END)

    # 3. Configuración de Persistencia (Checkpoints)
    # Nota: Usamos la ruta relativa para que se cree en el directorio de ejecución
    conn = sqlite3.connect("eva_agent_checkpoints.sqlite3", check_same_thread=False)
    memory = SqliteSaver(conn)
    
    return workflow.compile(checkpointer=memory)
