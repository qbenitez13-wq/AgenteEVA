import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import pandas as pd
import numpy as np
import os
import uuid
from typing import Dict, Any, List
from eva_agent.config import settings

class VisualsGenerator:
    """
    Generador unificado de visualizaciones financieras para el Agente EVA.
    Produce archivos PNG de alta resolución listos para inyección en Word/Streamlit.
    """

    # Configuración de apariencia
    CORP_BLUE = '#1B365D'
    LIGHT_BLUE = '#4C8CD1'
    ACCENT_RED = '#E03C31'
    ACCENT_GREEN = '#28A745'
    ACCENT_YELLOW = '#FFC107'
    TEXT_COLOR = '#333333'
    BG_COLOR = '#ffffff'
    DPI = 150

    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or os.path.join(settings.OUTPUT_DIR, 'visuals')
        os.makedirs(self.output_dir, exist_ok=True)
        self.uid = str(uuid.uuid4())[:8]

        # Umbral configurable para semáforo (por defecto 10,000)
        self.threshold = float(os.environ.get("EVA_THRESHOLD_POSITIVE", 10000))
        
        # Configurar estilo global
        plt.style.use('default')
        plt.rcParams['font.family'] = 'sans-serif'
        plt.rcParams['text.color'] = self.TEXT_COLOR
        plt.rcParams['axes.labelcolor'] = self.TEXT_COLOR
        plt.rcParams['xtick.color'] = self.TEXT_COLOR
        plt.rcParams['ytick.color'] = self.TEXT_COLOR

    def generate_all(self, state: Dict[str, Any]) -> List[str]:
        """Genera todos los gráficos y devuelve la lista de rutas PNG."""
        paths = []
        
        # Obtener métricas o fallback a mock
        nopat = state.get('nopat_calculado', 150000)
        cargo_capital = state.get('cargo_capital_calculado', 100000)
        eva = state.get('resultado_eva_calculado', 50000)
        ratios = state.get('metricas_calculadas', {})
        consolidacion = state.get('consolidacion_llm3', {})
        empresa = state.get('empresa', 'Empresa Ejemplo')
        periodo = state.get('periodo', '2023')
        
        paths.append(self.generate_eva_components(nopat, cargo_capital, eva))
        paths.append(self.generate_key_ratios(ratios, empresa, periodo))
        paths.append(self.generate_eva_gauge(eva))
        paths.append(self.generate_semaforo(eva))
        paths.append(self.generate_agreements_matrix(consolidacion))
        
        return [p for p in paths if p is not None]

    def _get_filepath(self, name: str) -> str:
        return os.path.join(self.output_dir, f"{name}_{self.uid}.png")

    def generate_eva_components(self, nopat: float, cargo_capital: float, eva: float) -> str:
        """1. Gráfico de barras agrupadas: NOPAT vs. Cargo de Capital."""
        filepath = self._get_filepath("eva_components")
        
        fig, ax = plt.subplots(figsize=(8, 5), dpi=self.DPI)
        
        labels = ['NOPAT', 'Cargo de Capital']
        values = [nopat, cargo_capital]
        colors = [self.CORP_BLUE, self.LIGHT_BLUE]
        
        bars = ax.bar(labels, values, color=colors, width=0.6)
        
        ax.set_ylabel('Monto ($)')
        ax.set_title('Componentes del EVA', fontweight='bold', pad=20)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Anotar valores
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'${height:,.0f}',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom', fontweight='bold')
                        
        # Caja flotante con el resultado del EVA
        color_eva = self.ACCENT_GREEN if eva > 0 else self.ACCENT_RED
        sign = "+" if eva > 0 else ""
        texto_eva = f"Resultado EVA: {sign}${eva:,.0f}"
        
        ax.text(0.95, 0.95, texto_eva, 
                transform=ax.transAxes, 
                fontsize=12,
                verticalalignment='top', 
                horizontalalignment='right',
                bbox=dict(boxstyle='round,pad=0.5', facecolor=color_eva, alpha=0.1, edgecolor=color_eva),
                color=color_eva, fontweight='bold')

        plt.tight_layout()
        plt.savefig(filepath, bbox_inches='tight')
        plt.close()
        return filepath

    def generate_key_ratios(self, ratios: Dict[str, float], empresa: str, periodo: str) -> str:
        """2. Gráfico comparativo de indicadores clave (Ratios de apoyo)."""
        if not ratios:
            # Mock ratios si están vacíos
            ratios = {
                'Margen Operativo': 0.15,
                'ROIC': 0.12,
                'ROE': 0.18,
                'Deuda/Capital': 0.45
            }
            
        filepath = self._get_filepath("key_ratios")
        fig, ax = plt.subplots(figsize=(8, 5), dpi=self.DPI)
        
        names = list(ratios.keys())
        values = [float(v) for v in ratios.values()]
        
        # Convertir a porcentaje para visualización si son menores a 1 (como usualmente son los márgenes)
        display_vals = [v * 100 if abs(v) <= 2 else v for v in values]
        suffixes = ['%' if abs(v) <= 2 else 'x' for v in values]

        bars = ax.barh(names, display_vals, color=self.CORP_BLUE, alpha=0.8)
        
        ax.set_title(f'Indicadores Clave - {empresa} ({periodo})', fontweight='bold')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        for bar, raw_v, val, suf in zip(bars, values, display_vals, suffixes):
            ax.text(val + (max(display_vals)*0.01), bar.get_y() + bar.get_height()/2, 
                    f'{raw_v*100:,.1f}%' if suf == '%' else f'{raw_v:,.2f}',
                    va='center', color=self.TEXT_COLOR, fontweight='bold')

        plt.tight_layout()
        plt.savefig(filepath, bbox_inches='tight')
        plt.close()
        return filepath

    def generate_eva_gauge(self, eva: float) -> str:
        """3. Gráfico EVA frente al umbral (Gauge lineal / Progress)."""
        filepath = self._get_filepath("eva_gauge")
        fig, ax = plt.subplots(figsize=(8, 2), dpi=self.DPI)
        
        # Definir dominios visuales para la barra basados en el threshold
        max_val = max(abs(eva) * 1.5, self.threshold * 2)
        if max_val == 0: max_val = 10000

        # Background bar
        ax.barh([0], [max_val * 2], left=-max_val, color='#EEEEEE', height=0.5)
        
        # Color determiner
        if eva > self.threshold:
            color = self.ACCENT_GREEN
        elif eva > 0:
            color = self.ACCENT_YELLOW
        else:
            color = self.ACCENT_RED
            
        # Target EVA bar
        left = 0 if eva > 0 else eva
        width = abs(eva)
        ax.barh([0], [width], left=left, color=color, height=0.5)
        
        # Zero line
        ax.axvline(0, color='w', linewidth=4)
        ax.axvline(0, color='gray', linewidth=2, linestyle='--')
        
        # Umbral Positive Line
        ax.axvline(self.threshold, color=self.ACCENT_GREEN, linewidth=2, linestyle=':')
        ax.text(self.threshold, 0.35, f'Umbral (${self.threshold:,.0f})', ha='center', color=self.ACCENT_GREEN, fontsize=9)
        
        ax.set_xlim(-max_val, max_val)
        ax.set_yticks([]) # Hide y ticks
        ax.set_title('Desempeño EVA frente a Umbrales', fontweight='bold', pad=15)
        
        # Anotar valor actual
        ax.annotate(f'${eva:,.0f}', xy=(eva, 0), xytext=(0, -25), 
                    textcoords='offset points', ha='center', 
                    bbox=dict(boxstyle='round,pad=0.3', fc='w', ec=color),
                    fontweight='bold', color=color)

        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_visible(False)

        plt.tight_layout()
        plt.savefig(filepath, bbox_inches='tight')
        plt.close()
        return filepath

    def generate_semaforo(self, eva: float) -> str:
        """4. Semáforo de evaluación."""
        filepath = self._get_filepath("semaforo")
        fig, ax = plt.subplots(figsize=(3, 6), dpi=self.DPI)
        
        # Dibujar caja del semáforo
        from matplotlib.patches import FancyBboxPatch
        rect = FancyBboxPatch((0.2, 0.1), 0.6, 0.8, boxstyle="round,pad=0.05", facecolor='#222222', edgecolor='#111111', 
                         linewidth=2)
        ax.add_patch(rect)
        
        colors = ['#440000', '#444400', '#004400'] # Apagado (Red, Yellow, Green)
        if eva > self.threshold:
            colors[2] = self.ACCENT_GREEN
            txt = "EXCELENTE"
            tcolor = self.ACCENT_GREEN
        elif eva > 0:
            colors[1] = self.ACCENT_YELLOW
            txt = "NEUTRO"
            tcolor = self.ACCENT_YELLOW
        else:
            colors[0] = self.ACCENT_RED
            txt = "ALERTA"
            tcolor = self.ACCENT_RED

        # Luces (de arriba a abajo: Rojo, Amarillo, Verde) -> Y coords: 0.75, 0.5, 0.25
        y_centers = [0.75, 0.5, 0.25]
        
        for y, color in zip(y_centers, colors):
            circle = plt.Circle((0.5, y), 0.1, color=color, zorder=10)
            ax.add_patch(circle)
            
            # Brillo interno (Highlight)
            if color not in ['#440000', '#444400', '#004400']:
                highlight = plt.Circle((0.47, y+0.03), 0.03, color='white', alpha=0.4, zorder=11)
                ax.add_patch(highlight)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        
        plt.title('Calificación General', fontweight='bold', pad=15)
        ax.text(0.5, 0.02, txt, ha='center', va='center', fontweight='bold', color=tcolor, fontsize=12)

        plt.savefig(filepath, bbox_inches='tight', transparent=True)
        plt.close()
        return filepath

    def generate_agreements_matrix(self, consolidacion: Dict[str, Any]) -> str:
        """5. Matriz de acuerdos y desacuerdos (Tabla renderizada como imagen)."""
        if not consolidacion:
             consolidacion = {
                 'acuerdos': ['Eficiencia operativa superior al promedio.', 'Costos variables bajo control.'],
                 'desacuerdos': ['Perspectiva de crecimiento futuro es debatible.'],
                 'pendientes': ['Validar tasa libre de riesgo en Q4.']
             }
             
        filepath = self._get_filepath("agreements_matrix")
        fig, ax = plt.subplots(figsize=(10, 6), dpi=self.DPI)
        ax.axis('off')
        
        # Preparar datos para la tabla
        cell_text = []
        colors = []
        import textwrap
        
        for category, items, bg_color in [
            ('Acuerdos', consolidacion.get('acuerdos', []), '#d4edda'),
            ('Desacuerdos', consolidacion.get('desacuerdos', []), '#f8d7da'),
            ('Pendientes', consolidacion.get('pendientes', []), '#fff3cd') # Pueden no existir, pero se soportan si el LLM los manda
        ]:
            if not items:
                items = ["Ninguno detectado."]
            
            wrapped_items = [textwrap.fill(item, width=70) for item in items]
            text_join = "\n• ".join([""] + wrapped_items).strip()
            cell_text.append([category, text_join])
            colors.append([bg_color, '#ffffff']) # Categoría tiene color, descripción fondo blanco
            
        table = ax.table(cellText=cell_text,
                         colLabels=['Categoría de Consenso', 'Detalles Estratégicos'],
                         cellColours=colors,
                         loc='center',
                         cellLoc='left',
                         colWidths=[0.25, 0.75])
                         
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 6) # Escalar altura de las filas para acomodar multilinea
        
        # Estilizar headers
        for j, cell in enumerate(table.get_celld().values()):
            # La primera fila (headers)
            if cell.get_text().get_text() in ['Categoría de Consenso', 'Detalles Estratégicos']:
                cell.set_facecolor(self.CORP_BLUE)
                cell.get_text().set_color('white')
                cell.get_text().set_fontweight('bold')
                cell.set_text_props(ha='center')
        
        plt.title('Matriz de Consenso IA', fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(filepath, bbox_inches='tight')
        plt.close()
        return filepath
