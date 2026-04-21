import os
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from typing import Dict, Any
from eva_agent.config import settings

def _add_heading(doc, text: str, level: int = 1):
    heading = doc.add_heading(text, level=level)
    # Estilizado corporativo básico
    for run in heading.runs:
        run.font.color.rgb = None # docx usa tema nativo

def generar_fase_1_tablas(state: Dict[str, Any]) -> str:
    """Sub-nodo 1: Portada y Secciones 1 a 5 (Tablas de Datos)"""
    doc = Document()
    empresa = state.get('empresa', 'Sin Empresa')
    periodo = state.get('periodo', 'Sin Periodo')
    fecha = datetime.now().strftime("%d de %B, %Y")
    
    # Portada
    title = doc.add_heading('Informe Analítico de Creación de Valor (EVA)', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph('\n')
    doc.add_paragraph(f'Empresa: {empresa}').alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(f'Período Evaluado: {periodo}').alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph(f'Fecha de Generación: {fecha}').alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph('\nGenerado autónomamente por: Agente EVA v6.2').alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    # S1 - Resumen Ejecutivo
    _add_heading(doc, '1. Resumen Ejecutivo')
    eva = state.get('resultado_eva_calculado') or 0
    semaforo = "Positivo (Creación)" if eva > 10000 else "Neutro" if eva >= 0 else "Negativo (Destrucción)"
    doc.add_paragraph(f'Resultado EVA: ${eva:,.2f} - {semaforo}')
    
    cons_llm = state.get('consolidacion_llm3', {})
    doc.add_paragraph(f"Síntesis IA: {cons_llm.get('sintesis', 'N/A')}")
    doc.add_paragraph(f"Recomendación General: {cons_llm.get('recomendacion', 'N/A')}")
    
    wacc = state.get('wacc_valor', 0)
    doc.add_paragraph(f'WACC Aplicado: {wacc*100}% (Fuente: {state.get("wacc_fuente", "Defecto")})')

    # S2 - Datos de la empresa
    _add_heading(doc, '2. Datos de la Empresa')
    doc.add_paragraph(f'Archivos procesados: {", ".join(state.get("archivos_entrada", []))}')
    doc.add_paragraph(f'Observaciones previas: {state.get("observaciones_usuario", "Ninguna")}')

    # S3 - Período evaluado
    _add_heading(doc, '3. Alcance del Período Evaluado')
    doc.add_paragraph(f'Análisis circunscrito a datos correspondientes al período {periodo}.')

    # S4 - Hallazgos clave
    _add_heading(doc, '4. Hallazgos Clave')
    doc.add_paragraph('Principales impulsores o detractores de valor, extraídos del análisis LLM:')
    doc.add_paragraph(state.get('evaluacion_llm1', 'Sin análisis profundo.'))

    # S5 - Análisis por dimensión (Tablas)
    _add_heading(doc, '5. Análisis Cuantitativo y Cálculo EVA')
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Light Shading Accent 1'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Métrica'
    hdr_cells[1].text = 'Valor'

    metrics = [
        ('Ventas Totales', state.get('datos_normalizados', {}).get('income_statement', {}).get('ventas_totales')),
        ('EBIT Estimado', state.get('ebit_calculado')),
        ('NOPAT Generado', state.get('nopat_calculado')),
        ('Capital Invertido', state.get('capital_invertido_calculado')),
        ('Cargo de Capital', state.get('cargo_capital_calculado')),
        ('Resultado EVA', state.get('resultado_eva_calculado'))
    ]
    
    for metric_name, val in metrics:
        row_cells = table.add_row().cells
        row_cells[0].text = metric_name
        row_cells[1].text = f"${val:,.2f}" if val is not None else "N/A"
        
    doc.add_page_break()
    
    os.makedirs(settings.TEMP_DIR, exist_ok=True)
    temp_path = os.path.join(settings.TEMP_DIR, "informe_fase1.docx")
    doc.save(temp_path)
    return temp_path

def generar_fase_2_graficos(state: Dict[str, Any], doc_path: str) -> str:
    """Sub-nodo 2: Inserción de Gráficos (Sección 6)"""
    if not os.path.exists(doc_path):
        raise FileNotFoundError("Documento fase 1 no encontrado.")
        
    doc = Document(doc_path)
    
    # S6 - Gráficos
    _add_heading(doc, '6. Visualizaciones de Desempeño')
    visuales = state.get("visuales_generados", [])
    if not visuales:
        doc.add_paragraph("No se generaron gráficos en este análisis.")
    else:
        from docx.shared import Cm
        for idx, img_path in enumerate(visuales):
            if os.path.exists(img_path):
                if "semaforo" in img_path:
                    doc.add_picture(img_path, width=Cm(3), height=Cm(6))
                else:
                    doc.add_picture(img_path, width=Inches(5.5))
                doc.add_paragraph(f"Ilustración {idx+1}")
            else:
                doc.add_paragraph(f"_[Gráfico no disponible: {os.path.basename(img_path)}]_")
                
    doc.add_page_break()
    temp_path2 = os.path.join(settings.TEMP_DIR, "informe_fase2.docx")
    doc.save(temp_path2)
    return temp_path2

def generar_fase_3_ensamblaje(state: Dict[str, Any], doc_path: str) -> str:
    """Sub-nodo 3: Secciones 7 a 11 y guardado definitivo"""
    if not os.path.exists(doc_path):
        raise FileNotFoundError("Documento fase 2 no encontrado.")
        
    doc = Document(doc_path)
    cons_llm = state.get('consolidacion_llm3', {})
    
    # S7 - Observaciones de consenso
    _add_heading(doc, '7. Observaciones de Consenso IA')
    for ac in cons_llm.get('acuerdos', []):
        doc.add_paragraph(ac, style='List Bullet')

    # S8 - Opiniones pendientes / Desacuerdos
    _add_heading(doc, '8. Opiniones Divergentes (Desacuerdos)')
    des = cons_llm.get('desacuerdos', [])
    if not des: doc.add_paragraph("No hay desacuerdos identificados.")
    for d in des: doc.add_paragraph(d, style='List Bullet')

    # S9 - Recomendación final
    _add_heading(doc, '9. Recomendación Estratégica')
    doc.add_paragraph(cons_llm.get('recomendacion', 'N/A'))

    # S10 - Trazabilidad resumida
    _add_heading(doc, '10. Trazabilidad del Sistema')
    trazabilidad = (
        f"Versión de motor: 6.2\n"
        f"WACC Inyectado vía: {state.get('wacc_fuente')}\n"
        f"Compresión de tokens aplicada: {'Sí' if state.get('compresion_aplicada') else 'No'}\n"
        f"Duración de etapas: {len(state.get('estado_etapas', {}))} nodos cruzados."
    )
    doc.add_paragraph(trazabilidad)

    # S11 - Anexos
    _add_heading(doc, '11. Anexos Metodológicos')
    doc.add_paragraph('Variables críticas y normalizadas usadas en el modelo:')
    norm_data = state.get('datos_normalizados', {})
    for key, sector in norm_data.items():
        doc.add_paragraph(f"- {str(key).upper()}:")
        if isinstance(sector, dict):
            for k, v in sector.items():
                doc.add_paragraph(f"  • {k}: {v}")
    
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)
    empresa = "".join([c if c.isalnum() else "_" for c in state.get("empresa", "Empresa")])
    periodo_str = str(state.get('periodo', 'N_A'))
    periodo = "".join([c if c.isalnum() else "_" for c in periodo_str])
    final_path = os.path.join(settings.REPORTS_DIR, f"INFORME_EVA_{empresa}_{periodo}.docx")
    doc.save(final_path)
    return final_path

# Función legacy que ahora envuelve los tres pasos para regeneración manual rápida
def regenerar_word(state: Dict[str, Any]) -> str:
    path1 = generar_fase_1_tablas(state)
    path2 = generar_fase_2_graficos(state, path1)
    return generar_fase_3_ensamblaje(state, path2)
