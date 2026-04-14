import json
from typing import Dict, Any, List, Tuple, Optional
from eva_agent.config import settings

class ContextCompressor:
    """
    Gestiona la ventana de contexto de los LLMs aplicando una estrategia 
    de priorización en 3 niveles para hardware local limitado.
    """
    
    # Estimación: 1 token ≈ 4 caracteres
    CHARS_PER_TOKEN = 4

    def __init__(self, token_limit: Optional[int] = None):
        self.token_limit = token_limit or settings.CONTEXT_TOKEN_LIMIT
        self.char_limit = self.token_limit * self.CHARS_PER_TOKEN

    def compress(self, context: Dict[str, Any]) -> Tuple[Dict[str, Any], bool, Dict[str, List[str]]]:
        """
        Analiza el contexto y aplica recortes selectivos si excede el límite de caracteres.
        Retorna: (contexto_final, fue_comprimido, detalle_compresion)
        """
        current_json = json.dumps(context, ensure_ascii=False)
        if len(current_json) <= self.char_limit:
            return context, False, {
                'elementos_incluidos': list(context.keys()),
                'elementos_resumidos': [],
                'elementos_excluidos': []
            }

        detalle = {
            'elementos_incluidos': [],
            'elementos_resumidos': [],
            'elementos_excluidos': []
        }

        # Definición de prioridades
        P1_KEYS = [
            'empresa', 'periodo', 'resultado_eva', 'ebit', 'nopat', 
            'capital_invertido', 'cargo_capital', 'wacc', 'wacc_fuente',
            'ventas_totales', 'costo_ventas', 'gastos_op', 'tasa_impuestos',
            'activos_op', 'pasivos_sin_costo', 'advertencias'
        ]
        P2_KEYS = ['ratios']
        P3_KEYS = ['detalles_subcuentas', 'datos_historicos', 'notas_adicionales']

        # Construcción del contexto comprimido
        compressed_ctx = {}

        # 1. Cargar Prioridad 1 (Inamovible)
        for key in P1_KEYS:
            if key in context:
                compressed_ctx[key] = context[key]
                detalle['elementos_incluidos'].append(key)

        # 2. Cargar Prioridad 2 (Si hay espacio)
        for key in P2_KEYS:
            if key in context:
                # Verificar si cabe al añadirlo
                temp_ctx = compressed_ctx.copy()
                temp_ctx[key] = context[key]
                if len(json.dumps(temp_ctx, ensure_ascii=False)) <= self.char_limit:
                    compressed_ctx[key] = context[key]
                    detalle['elementos_incluidos'].append(key)
                else:
                    detalle['elementos_excluidos'].append(key)

        # 3. Cargar Prioridad 3 (Generalmente excluidos si hay compresión)
        for key in P3_KEYS:
            if key in context:
                # Solo se intentan meter si sobra mucho espacio después de P1 y P2
                temp_ctx = compressed_ctx.copy()
                temp_ctx[key] = context[key]
                if len(json.dumps(temp_ctx, ensure_ascii=False)) <= self.char_limit:
                    compressed_ctx[key] = context[key]
                    detalle['elementos_incluidos'].append(key)
                else:
                    detalle['elementos_excluidos'].append(key)

        return compressed_ctx, True, detalle
