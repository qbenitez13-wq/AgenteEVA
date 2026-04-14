import sys
import os
import uuid

# Path hack
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Modo MOCK para pruebas
os.environ["LLM_USE_MOCK"] = "true"

from eva_agent.app.workflow import create_eva_graph
from eva_agent.app.state.state import init_state

def test_full_workflow():
    print("\n--- Ejecutando Prueba End-to-End del Agente EVA ---")
    
    # Configuración del grafo
    app = create_eva_graph()
    
    # Estado inicial
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    initial_state = init_state()
    initial_state["empresa"] = "Test Corp"
    
    # Ejecución
    print("Iniciando grafo...")
    for output in app.stream(initial_state, config):
        for node_name, state_snapshot in output.items():
            print(f"-> Nodo ejecutado: {node_name}")
            # Verificamos si hay errores en el snapshot
            if state_snapshot.get("errores"):
                print(f"   [ERROR DETECTADO]: {state_snapshot['errores']}")

    # Verificación final
    final_state = app.get_state(config).values
    print("\n--- RESULTADO FINAL ---")
    print(f"Empresa: {final_state['empresa']}")
    print(f"EVA Calculado: {final_state.get('resultado_eva_calculado')}")
    print(f"Etapas completadas: {list(final_state['estado_etapas'].keys())}")
    
    if final_state.get("resultado_eva_calculado") is not None:
        print("\nESTADO GLOBAL: ÉXITO (Flujo completo)")
    else:
        print("\nESTADO GLOBAL: FALLO (Cálculo no realizado)")

if __name__ == "__main__":
    test_full_workflow()
