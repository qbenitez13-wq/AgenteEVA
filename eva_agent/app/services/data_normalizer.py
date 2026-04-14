from typing import Dict, Any, List
from eva_agent.app.state.state import AgentState, init_state

class DataNormalizer:
    """
    Normaliza los valores extraídos a la estructura interna JSON.
    """

    @staticmethod
    def normalize(extracted_values: Dict[str, float], report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Produce el JSON financiero uniforme.
        """
        # Estructura del JSON normalizado compatible con el estado
        normalized_json = {
            'periodo': 'Detectado desde archivo',
            'balance_sheet': {
                'activos_op': extracted_values.get('activos_op'),
                'pasivos_sin_costo': extracted_values.get('pasivos_sin_costo'),
            },
            'income_statement': {
                'ventas_totales': extracted_values.get('ventas_totales'),
                'costo_ventas': extracted_values.get('costo_ventas'),
                'gastos_op': extracted_values.get('gastos_op'),
                'tasa_impuestos': extracted_values.get('tasa_impuestos'),
                'ebit': extracted_values.get('ebit_calculado')
            },
            'observaciones': report.get('advertencias', [])
        }
        
        return normalized_json

    @classmethod
    def update_agent_state(cls, original_state: AgentState, normalized_json: Dict[str, Any], report: Dict[str, Any]) -> AgentState:
        """
        Actualiza el estado del agente con la información normalizada.
        """
        original_state['datos_normalizados'] = normalized_json
        original_state['reporte_interpretacion'] = report
        original_state['modo_carga'] = report.get('modo_carga')
        
        # Guardamos datos crudos simplificados si es necesario
        original_state['datos_crudos_excel'] = normalized_json  # Por ahora igual a normalizado
        
        # Si la lectura es confirmada, marcamos estado respectivo
        original_state['confirmacion_usuario'] = (report.get('status') == 'Lectura confirmada')
        
        return original_state
