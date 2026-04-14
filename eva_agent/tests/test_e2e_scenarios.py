import sys
import os
import uuid
import pytest

# Asegurar path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from eva_agent.app.workflow import create_eva_graph
from eva_agent.app.state.state import init_state
from eva_agent.app.services.wacc_resolver import WACCResolver
from eva_agent.app.tools.eva_tool import calculate_eva

@pytest.fixture
def mock_state():
    state = init_state()
    state["empresa"] = "Quality Assurance Corp"
    state["periodo"] = "2024"
    state["datos_normalizados"] = {
        'income_statement': {'ventas_totales': 100000, 'costo_ventas': 40000, 'gastos_op': 20000, 'tasa_impuestos': 0.3},
        'balance_sheet': {'activos_op': 200000, 'pasivos_sin_costo': 50000}
    }
    state["ruta_word"] = "temp/mock.docx"
    return state

# --- ESCENARIOS E2E (Flujos Lógicos) ---

def test_flujo_wacc_usuario(mock_state):
    w_val, w_src, w_adv = WACCResolver.resolve(0.15)
    assert w_val == 0.15
    assert w_src == 'usuario'
    assert w_adv is None

def test_flujo_wacc_env(monkeypatch):
    monkeypatch.setenv("WACC_DEFAULT", "0.12")
    w_val, w_src, w_adv = WACCResolver.resolve(None)
    assert w_val == 0.12
    assert w_src == 'env'
    assert 'configuración' in w_adv.lower()

def test_flujo_wacc_seguridad(monkeypatch):
    monkeypatch.delenv("WACC_DEFAULT", raising=False)
    w_val, w_src, w_adv = WACCResolver.resolve(None)
    assert w_val == 0.10
    assert w_src == 'defecto_seguridad'
    assert 'seguridad' in w_adv.lower()

# --- ESCENARIOS DE ERROR (Hardening Físico) ---

def test_error_capital_negativo():
    res = calculate_eva(100, 50, 20, 0.3, 100, 150, 0.1) # pasivos > activos
    assert res.get("herramienta_eva_ejecutada") is False
    assert any("El Capital Invertido es negativo o cero" in e for e in res.get("herramienta_eva_errores", []))

def test_error_dato_faltante():
    res = calculate_eva(None, 50, 20, 0.3, 100, 50, 0.1)
    assert res.get("herramienta_eva_ejecutada") is False
    assert any("inválido o está ausente" in e for e in res.get("herramienta_eva_errores", []))

# Nota: El resto de los flujos E2E a nivel grafo exigen que el grafo funcione
# completo pero puenteado (modo demo). El agente soporta test de grafo general.

def test_flujo_completo_valido(monkeypatch, mock_state):
    monkeypatch.setenv("LLM_USE_MOCK", "True")
    app = create_eva_graph()
    
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    final_output = app.invoke(mock_state, config)
    
    assert final_output["estado_etapas"].get("node_herramienta_eva") == "COMPLETADO"
    assert final_output.get("ebit_calculado") == 40000.0  # 100k - 40k - 20k
    assert final_output.get("nopat_calculado") == 28000.0 # ebit * (1 - 0.3)
    assert final_output.get("capital_invertido_calculado") == 150000.0 # 200k - 50k
    
    assert final_output["estado_etapas"].get("node_word_ensamblado") == "COMPLETADO"
    assert "consolidacion_llm3" in final_output
