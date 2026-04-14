from eva_agent.app.state.state import AgentState, update_etapa
from eva_agent.app.services.visual_service import VisualsGenerator

def node_visuales(state: AgentState):
    """Genera los gráficos corporativos en PNG de alta resolución usando Matplotlib."""
    try:
        generator = VisualsGenerator()
        rutas_png = generator.generate_all(state)
        
        # Registrar en el estado para el consumo posterior de Word/Streamlit
        state["visuales_generados"] = rutas_png
        
    except Exception as e:
        if "errores" not in state: state["errores"] = []
        state["errores"].append(f"Error generando visuales: {str(e)}")
        
    return update_etapa(state, "node_visuales", "COMPLETADO")

from eva_agent.app.persistence.repository import EvaluacionRepository
from eva_agent.app.report.word_service import generar_fase_1_tablas, generar_fase_2_graficos, generar_fase_3_ensamblaje

def node_word_tablas(state: AgentState):
    """Fase 1: Crea el documento base con las 5 primeras secciones tabulares."""
    try:
        path1 = generar_fase_1_tablas(state)
        # Se guarda la ruta interna para el siguiente nodo en un campo temporal o en el mismo estado
        state["_temp_word_path"] = path1
        repo = EvaluacionRepository()
        repo.save_checkpoint("node_word_tablas", state)
    except Exception as e:
        state.setdefault("errores", []).append(f"Falla en sub-nodo 1 (Word): {str(e)}")
    return update_etapa(state, "node_word_tablas", "COMPLETADO")

def node_word_graficos(state: AgentState):
    """Fase 2: Retoma el documento e inserta visuales."""
    try:
        path1 = state.get("_temp_word_path")
        if path1:
            path2 = generar_fase_2_graficos(state, path1)
            state["_temp_word_path"] = path2
            repo = EvaluacionRepository()
            repo.save_checkpoint("node_word_graficos", state)
    except Exception as e:
        state.setdefault("errores", []).append(f"Falla en sub-nodo 2 (Word): {str(e)}")
    return update_etapa(state, "node_word_graficos", "COMPLETADO")

def node_word_ensamblado(state: AgentState):
    """Fase 3: Ensambla conclusiones LLM finales y cierra el documento."""
    try:
        path2 = state.get("_temp_word_path")
        if path2:
            final_path = generar_fase_3_ensamblaje(state, path2)
            state["ruta_word"] = final_path
            # Cleanup temp state val
            del state["_temp_word_path"]
            repo = EvaluacionRepository()
            repo.save_checkpoint("node_word_ensamblado", state)
    except Exception as e:
        state.setdefault("errores", []).append(f"Falla en sub-nodo 3 (Word): {str(e)}")
    return update_etapa(state, "node_word_ensamblado", "COMPLETADO")

from eva_agent.app.persistence.repository import EvaluacionRepository

def node_sqlite(state: AgentState):
    """Persiste el estado final en la tabla histórica de evaluaciones."""
    repo = EvaluacionRepository()
    try:
        repo.save_evaluacion(state)
        # Registramos el éxito en el log de rotación o campos extra si fuera necesario
    except Exception as e:
        if "errores" not in state: state["errores"] = []
        state["errores"].append(f"Error persistiendo en SQLite: {str(e)}")
        
    return update_etapa(state, "node_sqlite", "COMPLETADO")

def node_resultado_final(state: AgentState):
    """Prepara el objeto final para ser mostrado en Streamlit."""
    return update_etapa(state, "node_resultado_final", "COMPLETADO")
