from eva_agent.app.state.state import AgentState, update_etapa
from eva_agent.app.tools.eva_tool import calculate_eva

def node_inicio(state: AgentState):
    """Inicializa el estado del agente."""
    if not state.get("empresa"):
        state["empresa"] = "Empresa Mock S.A."
        state["periodo"] = "2023"
    return update_etapa(state, "node_inicio", "COMPLETADO")

def node_carga_excel(state: AgentState):
    """Stub: Simula la carga de archivos."""
    return update_etapa(state, "node_carga_excel", "COMPLETADO")

def node_inspeccion_estructural(state: AgentState):
    """Stub: Simula la detección de hojas y cuentas."""
    return update_etapa(state, "node_inspeccion_estructural", "COMPLETADO")

def node_normalizacion(state: AgentState):
    """Stub: Simula la conversión a JSON financiero."""
    return update_etapa(state, "node_normalizacion", "COMPLETADO")

def node_confirmacion_wacc(state: AgentState):
    """Stub: Resuelve el WACC por defecto (10%) para el flujo mock."""
    if state.get("wacc_valor") is None:
        state["wacc_valor"] = 0.10
        state["wacc_fuente"] = "defecto_seguridad"
    return update_etapa(state, "node_confirmacion_wacc", "COMPLETADO")

def node_validacion_minimos(state: AgentState):
    """Stub: Inyecta datos mock para que node_herramienta_eva funcione."""
    if not state.get("datos_normalizados"):
        state["datos_normalizados"] = {
            "income_statement": {
                "ventas_totales": 1000000.0,
                "costo_ventas": 400000.0,
                "gastos_op": 200000.0,
                "tasa_impuestos": 0.3
            },
            "balance_sheet": {
                "activos_op": 2000000.0,
                "pasivos_sin_costo": 500000.0
            }
        }
    return update_etapa(state, "node_validacion_minimos", "COMPLETADO")

def node_ratios(state: AgentState):
    """Stub: Simula el cálculo de ratios de apoyo."""
    return update_etapa(state, "node_ratios", "COMPLETADO")

def node_herramienta_eva(state: AgentState):
    """REAL: Invoca el motor determinístico de cálculo EVA."""
    is_data = state["datos_normalizados"]["income_statement"]
    bs_data = state["datos_normalizados"]["balance_sheet"]
    
    res = calculate_eva(
        ventas_totales=is_data.get("ventas_totales"),
        costo_ventas=is_data.get("costo_ventas"),
        gastos_op=is_data.get("gastos_op"),
        tasa_impuestos=is_data.get("tasa_impuestos"),
        activos_op=bs_data.get("activos_op"),
        pasivos_sin_costo=bs_data.get("pasivos_sin_costo"),
        wacc_aplicado=state.get("wacc_valor")
    )
    
    if res["herramienta_eva_ejecutada"]:
        state["resultado_eva_calculado"] = res["resultado_eva_calculado"]
        state["ebit_calculado"] = res["ebit_calculado"]
        state["nopat_calculado"] = res["nopat_calculado"]
        state["capital_invertido_calculado"] = res["capital_invertido_calculado"]
        state["cargo_capital_calculado"] = res["cargo_capital_calculado"]
        state["herramienta_eva_ejecutada"] = True
    else:
        state["errores"].extend(res["herramienta_eva_errores"])
        state["herramienta_eva_ejecutada"] = False

    return update_etapa(state, "node_herramienta_eva", "COMPLETADO")
