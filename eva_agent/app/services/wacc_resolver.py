from typing import Optional, Tuple
from eva_agent.config import settings

class WACCResolver:
    """
    Resuelve el valor del WACC basado en prioridades jerárquicas.
    """

    @staticmethod
    def resolve(user_wacc: Optional[float] = None) -> Tuple[float, str, Optional[str]]:
        """
        Retorna: (valor_wacc, fuente, advertencia)
        """
        # 1. Prioridad: Usuario (UI)
        if user_wacc is not None and isinstance(user_wacc, (int, float)):
            return float(user_wacc), 'usuario', None
        
        # 2. Prioridad: .env (Configuración)
        # Accedemos a settings.WACC_DEFAULT que ya leyó de .env o puso 0.10
        # Pero el usuario pide distinguir entre .env y valor de seguridad.
        # Check env original:
        import os
        env_val = os.getenv("WACC_DEFAULT")
        
        if env_val is not None:
            try:
                return float(env_val), 'env', (
                    'WACC obtenido de la configuración del sistema. '
                    'Verificar que el valor refleje la situación real de la empresa.'
                )
            except ValueError:
                pass

        # 3. Prioridad: Valor de seguridad (Default hardcoded)
        return 0.10, 'defecto_seguridad', (
            'WACC asignado por defecto de seguridad (10%). '
            'Este valor puede no reflejar la situación real. Se recomienda ingresar '
            'el WACC específico de la empresa antes de interpretar los resultados.'
        )
