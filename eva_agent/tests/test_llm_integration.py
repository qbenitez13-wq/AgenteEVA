import unittest
import os
import sys

# Path hack
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Configurar MOCK para el test
os.environ["LLM_USE_MOCK"] = "true"

from eva_agent.app.nodes.analysis_nodes import (
    node_contexto_analitico, node_llm1_evaluacion, 
    node_llm2_evaluacion, node_critica_llm1, 
    node_critica_llm2, node_consolidacion_llm3
)
from eva_agent.app.state.state import init_state

class TestLLMIntegration(unittest.TestCase):

    def setUp(self):
        self.state = init_state()
        self.state["empresa"] = "Empresa Test"
        self.state["periodo"] = "2023"
        self.state["ebit_calculado"] = 400000.0
        self.state["resultado_eva_calculado"] = 130000.0
        self.state["datos_normalizados"] = {
            "income_statement": {"ventas_totales": 1000000.0}
        }

    def test_llm_flow_mock(self):
        """Verifica que los nodos LLM se ejecuten y logueen rotaciones en modo mock."""
        
        # 1. Preparar contexto
        self.state = node_contexto_analitico(self.state)
        self.assertIn("resultado_eva", self.state["contexto_ia"])

        # 2. Invocación LLM 1
        self.state = node_llm1_evaluacion(self.state)
        self.assertIn("evaluacion_llm1", self.state)

        # 3. Invocación LLM 2
        self.state = node_llm2_evaluacion(self.state)
        self.assertIn("evaluacion_llm2", self.state)

        # 4. Invocación Crítica 1 -> 2
        self.state = node_critica_llm1(self.state)
        self.assertIn("critica_1_a_2", self.state)

        # 5. Invocación Crítica 2 -> 1
        self.state = node_critica_llm2(self.state)
        self.assertIn("critica_2_a_1", self.state)

        # 6. Invocación Consolidador (JSON)
        self.state = node_consolidacion_llm3(self.state)
        self.assertIn("sintesis", self.state["consolidacion_llm3"])
        self.assertEqual(len(self.state["rotaciones_memoria_log"]), 5)

        print("\nLog de rotaciones:")
        for log in self.state["rotaciones_memoria_log"]:
            print(f"- {log['timestamp']}: {log['modelo_liberado']} -> {log['status']}")

if __name__ == "__main__":
    unittest.main()
