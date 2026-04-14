import unittest
import sys
import os

# Añadir el path para encontrar eva_agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from eva_agent.app.tools.eva_tool import calculate_eva

class TestEVATool(unittest.TestCase):

    def setUp(self):
        self.valid_data = {
            'ventas_totales': 1000000.0,
            'costo_ventas': 400000.0,
            'gastos_op': 200000.0,
            'tasa_impuestos': 0.30,
            'activos_op': 2000000.0,
            'pasivos_sin_costo': 500000.0,
            'wacc_aplicado': 0.10,
            'wacc_fuente': 'usuario'
        }

    def test_eva_positivo(self):
        """1. Caso válido con EVA positivo."""
        # EBIT = 1,000,000 - 600,000 = 400,000
        # NOPAT = 400,000 * 0.7 = 280,000
        # CapInvertido = 2,000,000 - 500,000 = 1,500,000
        # CargoCapital = 1,500,000 * 0.10 = 150,000
        # EVA = 280,000 - 150,000 = 130,000
        res = calculate_eva(**self.valid_data)
        self.assertTrue(res['herramienta_eva_ejecutada'])
        self.assertEqual(res['resultado_eva_calculado'], 130000.0)

    def test_eva_negativo(self):
        """2. Caso válido con EVA negativo."""
        data = self.valid_data.copy()
        data['wacc_aplicado'] = 0.25  # Cargo sube a 375,000
        # EVA = 280,000 - 375,000 = -95,000
        res = calculate_eva(**data)
        self.assertTrue(res['herramienta_eva_ejecutada'])
        self.assertEqual(res['resultado_eva_calculado'], -95000.0)

    def test_tasa_impuestos_zero(self):
        """3. tasa_impuestos = 0 → debe fallar."""
        data = self.valid_data.copy()
        data['tasa_impuestos'] = 0.0
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])
        self.assertIn("Error en herramienta EVA", res['herramienta_eva_errores'][0])

    def test_tasa_impuestos_one(self):
        """4. tasa_impuestos = 1 → debe fallar."""
        data = self.valid_data.copy()
        data['tasa_impuestos'] = 1.0
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])

    def test_wacc_zero(self):
        """5. wacc_aplicado = 0 → debe fallar."""
        data = self.valid_data.copy()
        data['wacc_aplicado'] = 0.0
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])

    def test_wacc_gt_one(self):
        """6. wacc_aplicado > 1 → debe fallar."""
        data = self.valid_data.copy()
        data['wacc_aplicado'] = 1.1
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])

    def test_activos_lt_pasivos(self):
        """7. activos_op < pasivos_sin_costo → debe fallar."""
        data = self.valid_data.copy()
        data['activos_op'] = 100000.0
        data['pasivos_sin_costo'] = 500000.0
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])
        self.assertIn("activos_op debe ser mayor", res['herramienta_eva_errores'][0])

    def test_activos_eq_pasivos(self):
        """8. activos_op = pasivos_sin_costo → debe fallar."""
        data = self.valid_data.copy()
        data['activos_op'] = 500000.0
        data['pasivos_sin_costo'] = 500000.0
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])

    def test_campo_none(self):
        """9. Campo None → debe fallar indicando el campo."""
        data = self.valid_data.copy()
        data['ventas_totales'] = None
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])
        self.assertIn("ventas_totales", res['herramienta_eva_errores'][0])

    def test_tipo_incorrecto(self):
        """10. Campo con tipo incorrecto (str) → debe fallar."""
        data = self.valid_data.copy()
        data['gastos_op'] = "mucho_dinero"
        res = calculate_eva(**data)
        self.assertFalse(res['herramienta_eva_ejecutada'])

    def test_determinismo(self):
        """11. Determinismo: mismo input dos veces produce exactamente el mismo output."""
        res1 = calculate_eva(**self.valid_data)
        res2 = calculate_eva(**self.valid_data)
        self.assertEqual(res1, res2)

if __name__ == "__main__":
    unittest.main()
