from typing import Dict, List, Any, Optional, Tuple

class FinancialValidator:
    """
    Guardián de datos: Verifica que la información financiera sea suficiente 
    y lógica para proceder al cálculo del EVA.
    """

    MANDATORY_FIELDS = [
        'ventas_totales', 'costo_ventas', 'gastos_op', 
        'tasa_impuestos', 'activos_op', 'pasivos_sin_costo', 'wacc_aplicado'
    ]

    @staticmethod
    def validate_minimum_data(data: Dict[str, Any]) -> Tuple[bool, List[str], Optional[Dict[str, float]]]:
        """
        Verifica presencia, tipos numéricos y rangos lógicos.
        Retorna: (ok, faltantes_o_errores, datos_preparados)
        """
        errors = []
        prepared_data = {}

        # 1. Verificación de presencia y tipos numéricos
        for field in FinancialValidator.MANDATORY_FIELDS:
            val = data.get(field)
            if val is None:
                errors.append(f"El dato {field} está ausente.")
            elif not isinstance(val, (int, float)):
                errors.append(f"El dato {field} no es numérico.")
            else:
                prepared_data[field] = float(val)

        if errors:
            return False, errors, None

        # 2. Verificación de rangos lógicos
        # tasa_impuestos (0, 1) exclusive
        ti = prepared_data['tasa_impuestos']
        if not (0 < ti < 1):
            errors.append(f"Dato inválido: tasa_impuestos ({ti}) debe ser mayor que 0 y menor que 1.")

        # wacc_aplicado (0, 1) exclusive
        wa = prepared_data['wacc_aplicado']
        if not (0 < wa < 1):
            errors.append(f"Dato inválido: wacc_aplicado ({wa}) debe ser mayor que 0 y menor que 1.")

        # activos_op > pasivos_sin_costo
        aop = prepared_data['activos_op']
        psc = prepared_data['pasivos_sin_costo']
        if aop <= psc:
            errors.append(f"Dato inválido: activos_op ({aop}) debe ser mayor que pasivos_sin_costo ({psc}).")

        if errors:
            return False, errors, None

        return True, [], prepared_data
