import unittest
import sys
import os

# Path hack para encontrar eva_agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from eva_agent.app.services.wacc_resolver import WACCResolver
from eva_agent.app.services.validation import FinancialValidator
from eva_agent.app.services.ratios import FinancialRatios

class TestFinancialPrep(unittest.TestCase):

    def test_wacc_priority_user(self):
        """WACC: Prioridad 1 - Usuario."""
        val, fuente, adv = WACCResolver.resolve(user_wacc=0.15)
        self.assertEqual(val, 0.15)
        self.assertEqual(fuente, 'usuario')
        self.assertIsNone(adv)

    def test_wacc_priority_env(self):
        """WACC: Prioridad 2 - .env."""
        # Forzamos variable de entorno para el test
        os.environ["WACC_DEFAULT"] = "0.12"
        val, fuente, adv = WACCResolver.resolve(user_wacc=None)
        self.assertEqual(val, 0.12)
        self.assertEqual(fuente, 'env')
        self.assertIn("configuración del sistema", adv)

    def test_validation_success(self):
        """Validación: Caso exitoso con los 7 datos."""
        data = {
            'ventas_totales': 1000, 'costo_ventas': 400, 'gastos_op': 200,
            'tasa_impuestos': 0.3, 'activos_op': 1500, 'pasivos_sin_costo': 500,
            'wacc_aplicado': 0.1
        }
        ok, errors, prepared = FinancialValidator.validate_minimum_data(data)
        self.assertTrue(ok)
        self.assertEqual(len(errors), 0)
        self.assertEqual(prepared['ventas_totales'], 1000.0)

    def test_validation_fail_range(self):
        """Validación: Fallo por rango (tasa impuestos > 1)."""
        data = {
            'ventas_totales': 1000, 'costo_ventas': 400, 'gastos_op': 200,
            'tasa_impuestos': 1.5, 'activos_op': 1500, 'pasivos_sin_costo': 500,
            'wacc_aplicado': 0.1
        }
        ok, errors, prepared = FinancialValidator.validate_minimum_data(data)
        self.assertFalse(ok)
        self.assertIn("tasa_impuestos", errors[0])

    def test_ratios_calculation(self):
        """Ratios: Cálculo exitoso de ratios core."""
        data = {
            'ventas_totales': 1000, 'costo_ventas': 400, 'gastos_op': 200,
            'tasa_impuestos': 0.3, 'activos_op': 1500, 'ebit_calculado': 400,
            'activo_corriente': 500, 'pasivo_corriente': 250
        }
        res = FinancialRatios.calculate_all(data)
        self.assertEqual(res['ratios']['liquidez_corriente'], 2.0)
        self.assertEqual(res['ratios']['margen_operativo'], 0.4)
        # NOPAT = 400 * 0.7 = 280. ROA = 280 / 1500 = 0.1867
        self.assertAlmostEqual(res['ratios']['roa_operativo'], 0.1867, places=4)

if __name__ == "__main__":
    unittest.main()
