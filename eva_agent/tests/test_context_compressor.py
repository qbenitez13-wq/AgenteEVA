import unittest
import sys
import os

# Path hack
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from eva_agent.app.services.context_compressor import ContextCompressor

class TestContextCompressor(unittest.TestCase):

    def setUp(self):
        # Contexto base con Prioridad 1
        self.base_context = {
            "empresa": "Test Corp",
            "periodo": "2023",
            "resultado_eva": 130000.0,
            "ebit": 400000.0,
            "wacc": 0.10,
            "advertencias": "Ninguna"
        }
        
        # Elementos P2 y P3
        self.full_context = self.base_context.copy()
        self.full_context["ratios"] = {
            "liquidez": 2.5, "endeudamiento": 0.4, "margen_op": 0.35, "roa": 0.18
        }
        self.full_context["detalles_subcuentas"] = {
            "caja": 100000, "inventarios": 200000, "maquinaria": 500000, 
            "proveedores": 300000, "deuda_bancos": 200000, "capital": 1000000,
            "otros_activos": 100000, "otras_cuentas": 150000, "reserva_legal": 50000
        }

    def test_no_compression_needed(self):
        """Si el contexto es pequeño, no se aplica compresión."""
        compressor = ContextCompressor(token_limit=8000) # Límite grande
        ctx, aplicada, detalle = compressor.compress(self.full_context)
        self.assertFalse(aplicada)
        self.assertEqual(len(ctx), len(self.full_context))

    def test_compression_level_3(self):
        """Forzar compresión para eliminar P3."""
        # Ponemos un límite que solo deje pasar P1 y P2 aproximadamente
        # Tamaño base P1+P2 es ~250 caracteres. 
        # P3 añade ~300.
        compressor = ContextCompressor(token_limit=100) # 400 caracteres
        ctx, aplicada, detalle = compressor.compress(self.full_context)
        
        self.assertTrue(aplicada)
        self.assertIn("resultado_eva", ctx) # P1 conservado
        self.assertIn("ratios", ctx) # P2 conservado (si cabe)
        self.assertNotIn("detalles_subcuentas", ctx) # P3 excluido
        self.assertIn("detalles_subcuentas", detalle["elementos_excluidos"])

    def test_compression_level_2(self):
        """Forzar compresión extrema para eliminar P2 también."""
        compressor = ContextCompressor(token_limit=50) # 200 caracteres
        ctx, aplicada, detalle = compressor.compress(self.full_context)
        
        self.assertTrue(aplicada)
        self.assertIn("resultado_eva", ctx) # P1 conservado
        self.assertNotIn("ratios", ctx) # P2 excluido
        self.assertNotIn("detalles_subcuentas", ctx) # P3 excluido

if __name__ == "__main__":
    unittest.main()
