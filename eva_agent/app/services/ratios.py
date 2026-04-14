from typing import Dict, Any, Optional

class FinancialRatios:
    """
    Cálculo de ratios de apoyo financiero.
    """

    @staticmethod
    def calculate_all(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calcula los ratios diponibles basados en la información suministrada.
        """
        results = {
            'ratios': {},
            'no_calculados': []
        }

        # 1. Liquidez corriente
        ac = data.get('activo_corriente')
        pc = data.get('pasivo_corriente')
        if ac and pc and pc != 0:
            results['ratios']['liquidez_corriente'] = round(ac / pc, 2)
        else:
            results['no_calculados'].append('liquidez_corriente (Faltan activos/pasivos corrientes)')

        # 2. Endeudamiento total
        pt = data.get('pasivo_total')
        at = data.get('activo_total')
        if pt and at and at != 0:
            results['ratios']['endeudamiento_total'] = round(pt / at, 2)
        else:
            results['no_calculados'].append('endeudamiento_total (Faltan activos/pasivos totales)')

        # 3. Margen operativo (EBIT / Ventas)
        # Usamos ebit_calculado si existe, o calculamos uno rápido para el ratio
        ebit = data.get('ebit_calculado')
        ventas = data.get('ventas_totales')
        if ebit is None and ventas and data.get('costo_ventas') is not None and data.get('gastos_op') is not None:
             ebit = ventas - (data['costo_ventas'] + data['gastos_op'])
        
        if ebit is not None and ventas and ventas != 0:
            results['ratios']['margen_operativo'] = round(ebit / ventas, 4)
        else:
            results['no_calculados'].append('margen_operativo (Faltan ventas o EBIT)')

        # 4. ROA Operativo (NOPAT / Activos Op)
        tasa = data.get('tasa_impuestos')
        act_op = data.get('activos_op')
        if ebit is not None and tasa is not None and act_op and act_op != 0:
            nopat = ebit * (1 - tasa)
            results['ratios']['roa_operativo'] = round(nopat / act_op, 4)
        else:
            results['no_calculados'].append('roa_operativo (Faltan NOPAT o Activos Operativos)')

        return results
