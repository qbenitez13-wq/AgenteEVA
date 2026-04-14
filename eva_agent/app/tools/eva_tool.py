from typing import List, Dict, Optional, Any

def calculate_eva(
    ventas_totales: float,
    costo_ventas: float,
    gastos_op: float,
    tasa_impuestos: float,
    activos_op: float,
    pasivos_sin_costo: float,
    wacc_aplicado: float,
    wacc_fuente: str = "defecto"
) -> Dict[str, Any]:
    """
    Función determinística para el cálculo del Valor Económico Agregado (EVA).
    No produce resultados parciales ante fallos de validación.
    """
    inputs = {
        'ventas_totales': ventas_totales,
        'costo_ventas': costo_ventas,
        'gastos_op': gastos_op,
        'tasa_impuestos': tasa_impuestos,
        'activos_op': activos_op,
        'pasivos_sin_costo': pasivos_sin_costo,
        'wacc_aplicado': wacc_aplicado
    }
    
    errores = []

    # 1. Validaciones pre-cálculo de presencia y tipo
    for field, value in inputs.items():
        if value is None:
            errores.append(f"Error en herramienta EVA: El dato {field} es inválido o está ausente.")
        elif not isinstance(value, (int, float)) or isinstance(value, bool):  # bool is subclass of int
            errores.append(f"Error en herramienta EVA: El dato {field} es inválido o está ausente.")

    if errores:
        return _error_response(errores, {**inputs, 'wacc_fuente': wacc_fuente})

    # 2. Validaciones de dominio financiero
    if not (0 < tasa_impuestos < 1):
        errores.append("Error en herramienta EVA: El dato tasa_impuestos es inválido o está ausente.")
    
    if not (0 < wacc_aplicado < 1):
        errores.append("Error en herramienta EVA: El dato wacc_aplicado es inválido o está ausente.")
        
    if activos_op <= 0:
        errores.append("Error en herramienta EVA: El dato activos_op es inválido o está ausente.")
        
    if ventas_totales <= 0:
        # Aunque el usuario no pidió explícitamente ventas > 0 en el listado de fallos,
        # lo pidió en el listado de Entradas requeridas.
        errores.append("Error en herramienta EVA: El dato ventas_totales es inválido o está ausente.")

    if activos_op <= pasivos_sin_costo:
        errores.append("Error Crítico: El Capital Invertido es negativo o cero (Pasivos sin costo superan a los Activos Operativos). Revisar estructura de balance.")

    if errores:
        return _error_response(errores, {**inputs, 'wacc_fuente': wacc_fuente})

    # 3. Secuencia de cálculo (EBIT -> NOPAT -> Capital -> Cargo -> EVA)
    # EBIT = ventas_totales - (costo_ventas + gastos_op)
    ebit = ventas_totales - (costo_ventas + gastos_op)
    
    # NOPAT = EBIT * (1 - tasa_impuestos)
    nopat = ebit * (1.0 - tasa_impuestos)
    
    # capital_invertido = activos_op - pasivos_sin_costo
    capital_invertido = activos_op - pasivos_sin_costo
    
    # cargo_capital = capital_invertido * wacc_aplicado
    cargo_capital = capital_invertido * wacc_aplicado
    
    # resultado_eva = NOPAT - cargo_capital
    resultado_eva = nopat - cargo_capital

    return {
        'herramienta_eva_ejecutada': True,
        'herramienta_eva_errores': None,
        'datos_origen_herramienta': {**inputs, 'wacc_fuente': wacc_fuente},
        'ebit_calculado': float(round(ebit, 4)),
        'nopat_calculado': float(round(nopat, 4)),
        'capital_invertido_calculado': float(round(capital_invertido, 4)),
        'cargo_capital_calculado': float(round(cargo_capital, 4)),
        'resultado_eva_calculado': float(round(resultado_eva, 4))
    }

def _error_response(errores: List[str], origin: Dict[str, Any]) -> Dict[str, Any]:
    return {
        'herramienta_eva_ejecutada': False,
        'herramienta_eva_errores': errores,
        'datos_origen_herramienta': origin,
        'ebit_calculado': None,
        'nopat_calculado': None,
        'capital_invertido_calculado': None,
        'cargo_capital_calculado': None,
        'resultado_eva_calculado': None
    }
