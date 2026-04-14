import unittest
import json
import os
import sys

# Añadir el path para encontrar eva_agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from eva_agent.app.state.state import (
    init_state, 
    update_etapa, 
    serialize_state, 
    deserialize_state,
    validate_state
)

class TestAgentState(unittest.TestCase):

    def test_initialization(self):
        """Prueba que el estado inicial tenga los valores correctos."""
        state = init_state()
        self.assertEqual(state["empresa"], "")
        self.assertEqual(state["confirmacion_usuario"], False)
        self.assertIsNone(state["resultado_eva_calculado"])
        self.assertEqual(len(state["archivos_entrada"]), 0)

    def test_update_etapa(self):
        """Prueba la actualización de etapas trazables."""
        state = init_state()
        state = update_etapa(state, "CARGA_EXCEL", "COMPLETADO")
        self.assertEqual(state["estado_etapas"]["CARGA_EXCEL"], "COMPLETADO")
        self.assertEqual(state["checkpoint_etapa"], "CARGA_EXCEL")

    def test_serialization_cycle(self):
        """Prueba que la serialización y deserialización sean inversas perfectas."""
        state = init_state()
        state["empresa"] = "Google Antigravity"
        state["resultado_eva_calculado"] = 500000.0
        
        json_str = serialize_state(state)
        new_state = deserialize_state(json_str)
        
        self.assertEqual(state["empresa"], new_state["empresa"])
        self.assertEqual(state["resultado_eva_calculado"], new_state["resultado_eva_calculado"])
        self.assertEqual(len(new_state["errores"]), 0)

    def test_validation_logic(self):
        """Prueba la validación de consistencia herramienta vs resultado."""
        state = init_state()
        state["herramienta_eva_ejecutada"] = True
        state["resultado_eva_calculado"] = None
        
        issues = validate_state(state)
        self.assertTrue(len(issues) > 0)
        self.assertIn("Error de consistencia", issues[0])

if __name__ == "__main__":
    unittest.main()
