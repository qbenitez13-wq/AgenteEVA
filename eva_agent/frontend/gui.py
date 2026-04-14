import sys
import os
import uuid
import tempfile
import pandas as pd
import streamlit as st
import time

# Path hack
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import importlib
from eva_agent.config import settings
from eva_agent.app.workflow import create_eva_graph
from eva_agent.app.state.state import init_state
from eva_agent.app.services.excel_loader import ExcelLoader
from eva_agent.app.services.structure_detector import StructureDetector

# Forzar recarga de módulos para desarrollo (asegura v3.Precision)
importlib.reload(sys.modules['eva_agent.app.services.structure_detector'])

from eva_agent.app.services.data_normalizer import DataNormalizer
from eva_agent.app.services.wacc_resolver import WACCResolver
from eva_agent.app.persistence.repository import EvaluacionRepository
if 'eva_agent.app.persistence.repository' in sys.modules:
    importlib.reload(sys.modules['eva_agent.app.persistence.repository'])

from eva_agent.app.report.word_service import regenerar_word

def initialize_session():
    """Inicializa las variables persistentes en el estado de Streamlit."""
    if "screen" not in st.session_state:
        st.session_state.screen = "inicio"
    if "agent_state" not in st.session_state:
        st.session_state.agent_state = init_state()
    if "temp_files" not in st.session_state:
        st.session_state.temp_files = []

def render_resultado_completo(state: dict):
    """Componente reutilizable para mostrar el resultado de una evaluación."""
    eva = state.get("resultado_eva_calculado")
    if eva is None: eva = 0
    
    # 1. Semáforo
    if eva > 10000: # Umbral arbitario
        st.success(f"### EVA POSITIVO: ${eva:,.2f}")
    elif eva >= 0:
        st.warning(f"### EVA CERCANO A CERO: ${eva:,.2f}")
    else:
        st.error(f"### EVA NEGATIVO (Destrucción de Valor): ${eva:,.2f}")

    # 2. Indicadores Clave
    col1, col2, col3 = st.columns(3)
    nopat = state.get('nopat_calculado') or 0
    cap_inv = state.get('capital_invertido_calculado') or 0
    cargo_cap = state.get('cargo_capital_calculado') or 0
    
    col1.metric("NOPAT", f"${nopat:,.2f}")
    col2.metric("Capital Invertido", f"${cap_inv:,.2f}")
    col3.metric("Cargo de Capital", f"${cargo_cap:,.2f}")

    # 3. Detalle de Cálculo
    with st.expander("Ver detalle de cálculo determinístico"):
        ventas = state.get('datos_normalizados', {}).get('income_statement', {}).get('ventas_totales') or 0
        ebit = state.get('ebit_calculado') or 0
        wacc = state.get('wacc_valor') or 0
        st.write(f"**Ventas:** ${ventas:,.2f}")
        st.write(f"**EBIT:** ${ebit:,.2f}")
        st.write(f"**WACC Aplicado:** {wacc*100}% ({state.get('wacc_fuente', 'N/A')})")

    # 4. Interpretación IA
    st.subheader("Interpretación Estratégica (Consolidación AI)")
    consolidacion = state.get("consolidacion_llm3", {})
    if isinstance(consolidacion, dict):
        st.markdown(f"**Síntesis:** {consolidacion.get('sintesis', 'No disponible')}")
        
        acuerdos = consolidacion.get('acuerdos') or []
        desacuerdos = consolidacion.get('desacuerdos') or []
        
        col_acc, col_des = st.columns(2)
        with col_acc:
            if acuerdos:
                st.info("**Acuerdos:**\n" + "\n".join([f"- {a}" for a in acuerdos]))
            else:
                st.info("**Acuerdos:** No detectados.")
        with col_des:
            if desacuerdos:
                st.warning("**Desacuerdos:**\n" + "\n".join([f"- {d}" for d in desacuerdos]))
            else:
                 st.warning("**Desacuerdos:** No detectados.")
            
        st.success(f"**Recomendación:** {consolidacion.get('recomendacion', 'No disponible')}")
    else:
        st.write("Resultado en texto plano:")
        st.write(consolidacion)

    # 5. Trazabilidad de Contexto
    if state.get("compresion_aplicada"):
        st.warning("⚠️ El análisis de la IA se basó en un contexto comprimido debido al tamaño de los datos.")

    # 6. Descarga y Regeneración de Word
    st.divider()
    ruta_word = state.get("ruta_word")
    if ruta_word and os.path.exists(ruta_word):
        with open(ruta_word, "rb") as file:
            st.download_button(
                label="📄 Descargar Informe Word",
                data=file,
                file_name=os.path.basename(ruta_word),
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            )
    else:
        st.info("ℹ️ El archivo Word no se encontró en el sistema local.")
        if st.button("🔄 Regenerar Informe Word"):
            try:
                with st.spinner("Reconstruyendo documento..."):
                    nueva_ruta = regenerar_word(state)
                    if os.path.exists(nueva_ruta):
                        st.success("Informe regenerado con éxito.")
                        st.rerun()
                    else:
                        st.error("No se pudo regenerar el archivo.")
            except Exception as e:
                st.error(f"Error en la regeneración: {str(e)}")

def screen_inicio():
    st.header("Bienvenido al Agente EVA v6.2")
    
    # Comprobar si hay una sesión pendiente
    repo = EvaluacionRepository()
    in_progress = repo.get_in_progress_evaluation()
    
    if in_progress:
        st.warning(f"⚠️ Se detectó una evaluación interrumpida para **{in_progress.get('empresa')}** ({in_progress.get('periodo')})")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Continuar sesión pendiente", type="primary", use_container_width=True):
                st.session_state.agent_state = in_progress
                st.session_state.screen = "procesando"  # Retoma desde donde se quedó el flujo (o confirmación)
                st.rerun()
        with c2:
            if st.button("Descartar y comenzar de cero", use_container_width=True):
                repo.clear_checkpoint(in_progress.get('empresa'), in_progress.get('periodo'))
                st.rerun()
        
        st.divider()

    st.markdown("### Seleccione una opción para comenzar")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 Nueva Evaluación", use_container_width=True):
            st.session_state.screen = "nueva_evaluacion"
            st.rerun()
    with col2:
        if st.button("📚 Consultas Pasadas", use_container_width=True):
            st.session_state.screen = "consultas_pasadas"
            st.rerun()

def screen_nueva_evaluacion():
    st.header("Configuración de Nueva Evaluación")
    
    with st.form("form_evaluacion"):
        empresa = st.text_input("Nombre de la Empresa", placeholder="Corporativo Ejemplo S.A.")
        periodo = st.text_input("Período Evaluado", placeholder="Ejercicio 2023")
        observaciones = st.text_area("Observaciones Adicionales (Opcional)")
        
        col1, col2 = st.columns(2)
        with col1:
             wacc_input = st.number_input("WACC Personalizado (0.01 - 0.99)", min_value=0.0, max_value=1.0, value=0.0, step=0.01)
        
        is_demo = os.environ.get("LLM_USE_MOCK") == "True"
        if not is_demo:
            uploaded_files = st.file_uploader("Cargue archivos Excel (.xlsx, .xls)", accept_multiple_files=True)
        else:
            st.info("📂 Modo Demo Activo: Se utilizará automáticamente el archivo 'mock_finanzas_valido.xlsx'.")
            uploaded_files = True # Bypass
        
        submitted = st.form_submit_button("Iniciar Carga")
        
        if submitted:
            if not empresa or not periodo or not uploaded_files:
                st.error("Por favor complete todos los campos obligatorios y cargue al menos un archivo.")
            else:
                # 1. Guardar archivos temporales o usar mock
                temp_paths = []
                if is_demo:
                    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    temp_paths = [os.path.join(base_dir, "data_examples", "mock_finanzas_valido.xlsx")]
                else:
                    for uploaded_file in uploaded_files:
                        suffix = ".xlsx" if uploaded_file.name.endswith(".xlsx") else ".xls"
                        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                            tmp.write(uploaded_file.getvalue())
                            temp_paths.append(tmp.name)
                
                st.session_state.temp_files = temp_paths
                
                # 2. Pre-análisis (Lectura física y heurísticas)
                loader = ExcelLoader()
                raw_dfs = loader.load_files(temp_paths)
                
                detector = StructureDetector()
                analysis = detector.analyze_structures(raw_dfs)
                
                # 3. Guardar en estado
                state = st.session_state.agent_state
                state["empresa"] = empresa
                state["periodo"] = periodo
                state["observaciones_usuario"] = observaciones
                
                # Resolver WACC
                w_val, w_src, w_adv = WACCResolver.resolve(wacc_input if wacc_input > 0 else None)
                state["wacc_valor"] = w_val
                state["wacc_fuente"] = w_src
                state["wacc_advertencia"] = w_adv
                
                state["reporte_interpretacion"] = analysis["reporte"]
                state["datos_normalizados"] = DataNormalizer.normalize(analysis["valores_extraidos"], analysis["reporte"])
                
                st.session_state.agent_state = state
                st.session_state.screen = "confirmacion_lectura"
                st.rerun()

def screen_confirmacion_lectura():
    state = st.session_state.agent_state
    reporte = state["reporte_interpretacion"]
    
    st.header("Confirmación de Lectura")
    st.write(f"Empresa: **{state['empresa']}** | Período: **{state['periodo']}**")
    
    st.subheader("Análisis de Estructura")
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Hojas Detectadas:**")
        for hoja in reporte["hojas_detectadas"]:
            st.write(f"- {hoja['key'].split('|')[1]} ({hoja['tipo']})")
    with col2:
        st.write("**Cuentas Identificadas:**")
        reconocidas = reporte.get('cuentas_reconocidas', [])
        todas_requeridas = [
            'ventas_totales', 'costo_ventas', 'gastos_op', 
            'tasa_impuestos', 'activos_op', 'pasivos_sin_costo'
        ]
        
        todas_encontradas = all(any(r.startswith(cuenta) for r in reconocidas) for cuenta in todas_requeridas)
        
        for cuenta in todas_requeridas:
            encontrada = any(r.startswith(cuenta) for r in reconocidas)
            if encontrada:
                st.write(f"✅ {cuenta}")
            else:
                st.write(f"❌ {cuenta} (Faltante)")
    
    # Mostrar WACC
    st.subheader("Costo de Capital (WACC)")
    if state["wacc_fuente"] == "usuario":
        st.success(f"WACC definido por usuario: **{state['wacc_valor']*100}%**")
    elif state["wacc_fuente"] == "env":
        st.info(f"WACC obtenido de configuración: **{state['wacc_valor']*100}%**")
        st.caption(state["wacc_advertencia"])
    else:
        st.warning(f"WACC por defecto: **{state['wacc_valor']*100}%**")
        st.caption(state["wacc_advertencia"])

    if reporte["advertencias"]:
        with st.expander("Ver advertencias de ambigüedad"):
            for adv in reporte["advertencias"]:
                st.write(f"⚠️ {adv}")

    col1, col2 = st.columns(2)
    with col1:
        # Solo permitir continuar si la lectura no es insuficiente Y están todas las cuentas requeridas
        puede_continuar = (reporte["status"] != "Lectura insuficiente") and todas_encontradas
        if st.button("🚀 Continuar con el Análisis", use_container_width=True, disabled=not puede_continuar):
            st.session_state.screen = "procesando"
            st.rerun()
    with col2:
        if st.button("❌ Cancelar y Revisar", use_container_width=True):
            st.session_state.screen = "nueva_evaluacion"
            st.rerun()

def screen_procesando():
    st.header("Procesamiento en Curso")
    
    if "analisis_terminado" not in st.session_state:
        st.session_state.analisis_terminado = False
        st.session_state.stream_logs = []
        
    error_container = st.empty()
    
    with st.status("Agente EVA ejecutando flujo de trabajo...", expanded=True) as status:
        if not st.session_state.analisis_terminado:
            app = create_eva_graph()
            config = {"configurable": {"thread_id": str(uuid.uuid4())}}
            
            try:
                for output in app.stream(st.session_state.agent_state, config):
                    for node_name, state_snapshot in output.items():
                        msg = f"✅ Etapa superada: **{node_name}**"
                        st.write(msg)
                        st.session_state.stream_logs.append(msg)
                        time.sleep(0.1)
                        
                        st.session_state.agent_state.update(state_snapshot)
                        
                        if state_snapshot.get("errores"):
                            status.update(label="⚠️ Error en validaciones", state="error", expanded=False)
                            with error_container.container():
                                st.error(f"Se detuvo en: **{node_name}**")
                                for err in state_snapshot["errores"]:
                                    st.write(f"- 🚩 {err}")
                                
                                st.info("Diagnóstico de Auditoría (Reporte Crudo):")
                                reporte_full = st.session_state.agent_state.get("reporte_interpretacion", {})
                                st.json(reporte_full)
                                
                                st.button("Volver al Inicio", on_click=lambda: setattr(st.session_state, "screen", "inicio"))
                            return
            except Exception as e:
                status.update(label="🔥 Fallo Crítico", state="error", expanded=False)
                with error_container.container():
                    st.error(f"Fallo estructural del motor: {str(e)}")
                    st.button("Reiniciar Aplicación", on_click=lambda: st.session_state.clear())
                return
            
            st.session_state.analisis_terminado = True
            status.update(label="Análisis completado con éxito", state="complete", expanded=False)
        else:
            # Retener la visibilidad visual de los logs aunque el hilo principal se redibuje por el clic inferior
            for msg in st.session_state.stream_logs:
                st.write(msg)
            status.update(label="Análisis completado con éxito", state="complete", expanded=False)

    if st.session_state.analisis_terminado:
        st.success("El análisis ha finalizado. Puede ver los resultados financieros e interpretativos.")
        if st.button("Ver Resultados", use_container_width=True):
            st.session_state.screen = "resultado_final"
            del st.session_state["analisis_terminado"]
            del st.session_state["stream_logs"]
            st.rerun()

def screen_consultas_pasadas():
    st.header("Historial de Evaluaciones")
    repo = EvaluacionRepository()
    empresas = repo.get_all_companies()
    
    if not empresas:
        st.info("No hay evaluaciones guardadas en la base de datos.")
        return

    empresa_sel = st.selectbox("Seleccione una Empresa", ["---"] + empresas)
    
    if empresa_sel != "---":
        periodos = repo.get_periods_for_company(empresa_sel)
        periodo_names = [f"{p['periodo']} (Fecha: {p['fecha']})" for p in periodos]
        periodo_sel_name = st.selectbox("Seleccione un Período", ["---"] + periodo_names)
        
        if periodo_sel_name != "---":
            idx = periodo_names.index(periodo_sel_name)
            periodo_key = periodos[idx]["periodo"]
            
            state_recuperado = repo.get_full_state(empresa_sel, periodo_key)
            if state_recuperado:
                st.divider()
                render_resultado_completo(state_recuperado)
            else:
                st.error("No se pudo recuperar el estado de la evaluación.")

def screen_resultado_final():
    state = st.session_state.agent_state
    st.header(f"Resultados: {state['empresa']}")
    render_resultado_completo(state)
    
    if st.button("Realizar otra evaluación", type="primary"):
        st.session_state.screen = "inicio"
        st.session_state.agent_state = init_state()
        st.rerun()

def main():
    st.set_page_config(page_title="Agente EVA v6.2", page_icon="📈", layout="wide")
    st.title("Agente EVA v6.2")
    initialize_session()
    
    # Sidebar
    st.sidebar.title("Agente EVA 🤖")
    st.sidebar.caption(f"Versión {settings.VERSION}")
    
    st.sidebar.divider()
    demo_mode = st.sidebar.toggle("🌱 Modo Demo (Offline)", value=os.environ.get("LLM_USE_MOCK") == "True")
    if demo_mode:
        os.environ["LLM_USE_MOCK"] = "True"
        st.sidebar.info("Modo Demo Activo. Se usarán datos y respuestas prefabricadas.")
    else:
        if "LLM_USE_MOCK" in os.environ:
            del os.environ["LLM_USE_MOCK"]
            
    st.sidebar.divider()
    
    if st.sidebar.button("Volver al Inicio"):
        st.session_state.screen = "inicio"
        st.rerun()

    # Routing
    if st.session_state.screen == "inicio":
        screen_inicio()
    elif st.session_state.screen == "nueva_evaluacion":
        screen_nueva_evaluacion()
    elif st.session_state.screen == "confirmacion_lectura":
        screen_confirmacion_lectura()
    elif st.session_state.screen == "procesando":
        screen_procesando()
    elif st.session_state.screen == "resultado_final":
        screen_resultado_final()
    elif st.session_state.screen == "consultas_pasadas":
        screen_consultas_pasadas()

if __name__ == "__main__":
    main()
