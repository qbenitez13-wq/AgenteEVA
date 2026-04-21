import sqlite3
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from eva_agent.config import settings


class EvaluacionRepository:
    """
    Repositorio de trazabilidad completa para el Agente EVA v6.2.
    Implementa un esquema relacional para persistir y auditar la cadena de razonamiento y datos.
    """
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.DB_PATH
        self._init_db()

    def _init_db(self):
        """Inicializa las 10 tablas requeridas para trazabilidad profunda y puntos de guardado."""
        with sqlite3.connect(self.db_path) as conn:
            # 1. Tabla Principal
            conn.execute("""
                CREATE TABLE IF NOT EXISTS evaluaciones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    empresa TEXT NOT NULL,
                    periodo TEXT NOT NULL,
                    fecha TEXT NOT NULL,
                    estado TEXT NOT NULL,
                    UNIQUE(empresa, periodo)
                )
            """)
            # 2. Archivos Cargados
            conn.execute("""
                CREATE TABLE IF NOT EXISTS archivos_cargados (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    evaluacion_id INTEGER,
                    nombre TEXT,
                    modo_carga TEXT,
                    ruta_interna TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 3. Resultados Cuantitativos
            conn.execute("""
                CREATE TABLE IF NOT EXISTS resultados_cuantitativos (
                    evaluacion_id INTEGER PRIMARY KEY,
                    ebit REAL,
                    nopat REAL,
                    capital_invertido REAL,
                    cargo_capital REAL,
                    resultado_eva REAL,
                    datos_origen_json TEXT,
                    ratios_json TEXT,
                    wacc_valor REAL,
                    wacc_fuente TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 4. Evaluaciones LLM (1 y 2)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS evaluaciones_llm (
                    evaluacion_id INTEGER PRIMARY KEY,
                    evaluacion1_texto TEXT,
                    critica1_texto TEXT,
                    evaluacion2_texto TEXT,
                    critica2_texto TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 5. Prompts LLM (Trazabilidad auditoría)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS prompts_llm (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    evaluacion_id INTEGER,
                    nodo_origen TEXT,
                    prompt_enviado TEXT,
                    respuesta_recibida TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 6. Consolidación Final
            conn.execute("""
                CREATE TABLE IF NOT EXISTS consolidacion_final (
                    evaluacion_id INTEGER PRIMARY KEY,
                    sintesis TEXT,
                    acuerdos TEXT,
                    desacuerdos TEXT,
                    pendientes TEXT,
                    recomendacion TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 7. Documento Generado
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documento_generado (
                    evaluacion_id INTEGER PRIMARY KEY,
                    ruta_word TEXT,
                    fecha_generacion TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 8. Trazabilidad Interna
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trazabilidad_interna (
                    evaluacion_id INTEGER PRIMARY KEY,
                    estado_etapas_json TEXT,
                    errores_json TEXT,
                    tiempos_json TEXT,
                    rotaciones_memoria_json TEXT,
                    herramienta_eva_log_json TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 9. Trazabilidad Usuario
            conn.execute("""
                CREATE TABLE IF NOT EXISTS trazabilidad_usuario (
                    evaluacion_id INTEGER PRIMARY KEY,
                    resumen_texto TEXT,
                    FOREIGN KEY(evaluacion_id) REFERENCES evaluaciones(id)
                )
            """)
            # 10. Checkpoints (Retoma de proceso)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS checkpoints_proceso (
                    empresa TEXT,
                    periodo TEXT,
                    etapa_nombre TEXT,
                    timestamp TEXT,
                    estado_json TEXT,
                    PRIMARY KEY(empresa, periodo)
                )
            """)

    def _get_or_create_evaluacion(self, conn, empresa: str, periodo: str, estado: str = "en_progreso") -> int:
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn.execute("""
                INSERT INTO evaluaciones (empresa, periodo, fecha, estado)
                VALUES (?, ?, ?, ?)
            """, (empresa, periodo, fecha, estado))
            return conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        except sqlite3.IntegrityError:
            conn.execute("""
                UPDATE evaluaciones SET fecha = ?, estado = ? WHERE empresa = ? AND periodo = ?
            """, (fecha, estado, empresa, periodo))
            return conn.execute("SELECT id FROM evaluaciones WHERE empresa = ? AND periodo = ?", (empresa, periodo)).fetchone()[0]

    def save_checkpoint(self, etapa_nombre: str, state: Dict[str, Any]):
        """Persiste el estado íntegro para evitar pérdida de datos si el proceso falla."""
        empresa = state.get("empresa", "Desconocida")
        periodo = state.get("periodo", "Desconocido")
        if not empresa or not periodo: return # Solo guarda si hay entidad
            
        estado_json = json.dumps(state, ensure_ascii=False)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with sqlite3.connect(self.db_path) as conn:
            # 1. Update Checkpoints Table
            conn.execute("""
                INSERT OR REPLACE INTO checkpoints_proceso 
                (empresa, periodo, etapa_nombre, timestamp, estado_json)
                VALUES (?, ?, ?, ?, ?)
            """, (empresa, periodo, etapa_nombre, timestamp, estado_json))
            
            # 2. Update Main Status
            self._get_or_create_evaluacion(conn, empresa, periodo, "en_progreso")

    def get_in_progress_evaluation(self) -> Optional[Dict[str, Any]]:
        """Recupera la primera evaluación que quedó en estado 'en_progreso' en el checkpoint."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT c.estado_json, c.empresa, c.periodo 
                FROM checkpoints_proceso c
                JOIN evaluaciones e ON c.empresa = e.empresa AND c.periodo = e.periodo
                WHERE e.estado = 'en_progreso'
                ORDER BY c.timestamp DESC LIMIT 1
            """)
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
            return None

    def clear_checkpoint(self, empresa: str, periodo: str):
        """Limpia el estado de progreso cuando el usuario lo descarta o se completa."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM checkpoints_proceso WHERE empresa = ? AND periodo = ?", (empresa, periodo))

    def save_evaluacion(self, state: Dict[str, Any]):
        """Persiste todos los datos analíticos normalizados a través de las 10 tablas al finalizar."""
        empresa = state.get("empresa")
        periodo = state.get("periodo")
        if not empresa or not periodo: return
        
        with sqlite3.connect(self.db_path) as conn:
            eval_id = self._get_or_create_evaluacion(conn, empresa, periodo, "completado")
            
            # 2. Archivos Cargados
            conn.execute("DELETE FROM archivos_cargados WHERE evaluacion_id = ?", (eval_id,))
            modo_carga = state.get("modo_carga", "desconocido")
            for ach in state.get("archivos_entrada", []):
                conn.execute("""
                    INSERT INTO archivos_cargados (evaluacion_id, nombre, modo_carga, ruta_interna)
                    VALUES (?, ?, ?, ?)
                """, (eval_id, os.path.basename(ach), modo_carga, ach))

            # 3. Resultados Cuantitativos
            conn.execute("""
                INSERT OR REPLACE INTO resultados_cuantitativos 
                (evaluacion_id, ebit, nopat, capital_invertido, cargo_capital, resultado_eva, datos_origen_json, ratios_json, wacc_valor, wacc_fuente)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                eval_id,
                state.get("ebit_calculado"),
                state.get("nopat_calculado"),
                state.get("capital_invertido_calculado"),
                state.get("cargo_capital_calculado"),
                state.get("resultado_eva_calculado"),
                json.dumps(state.get("datos_origen_herramienta", {})),
                json.dumps(state.get("metricas_calculadas", {})),
                state.get("wacc_valor"),
                state.get("wacc_fuente")
            ))

            # 4. Evaluaciones LLM
            conn.execute("""
                INSERT OR REPLACE INTO evaluaciones_llm 
                (evaluacion_id, evaluacion1_texto, critica1_texto, evaluacion2_texto, critica2_texto)
                VALUES (?, ?, ?, ?, ?)
            """, (
                eval_id,
                state.get("evaluacion_llm1"),
                state.get("critica_llm1_sobre_llm2"),
                state.get("evaluacion_llm2"),
                state.get("critica_llm2_sobre_llm1")
            ))

            # 6. Consolidacion Final
            cons = state.get("consolidacion_llm3", {})
            if isinstance(cons, dict):
                conn.execute("""
                    INSERT OR REPLACE INTO consolidacion_final 
                    (evaluacion_id, sintesis, acuerdos, desacuerdos, pendientes, recomendacion)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    eval_id,
                    cons.get("sintesis"),
                    json.dumps(cons.get("acuerdos", [])),
                    json.dumps(cons.get("desacuerdos", [])),
                    json.dumps(cons.get("pendientes", [])),
                    cons.get("recomendacion")
                ))

            # 7. Documento Generado
            conn.execute("""
                INSERT OR REPLACE INTO documento_generado 
                (evaluacion_id, ruta_word, fecha_generacion)
                VALUES (?, ?, ?)
            """, (eval_id, state.get("ruta_word"), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

            # 8. Trazabilidad
            conn.execute("""
                INSERT OR REPLACE INTO trazabilidad_interna 
                (evaluacion_id, estado_etapas_json, errores_json, rotaciones_memoria_json)
                VALUES (?, ?, ?, ?)
            """, (
                eval_id,
                json.dumps(state.get("estado_etapas", {})),
                json.dumps(state.get("errores", [])),
                json.dumps(state.get("rotaciones_memoria_log", []))
            ))
            
            # Limpiar Checkpoint
            conn.execute("DELETE FROM checkpoints_proceso WHERE empresa = ? AND periodo = ?", (empresa, periodo))

    def get_all_companies(self) -> List[str]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT DISTINCT empresa FROM evaluaciones ORDER BY empresa ASC")
            return [row[0] for row in cursor.fetchall()]

    def get_periods_for_company(self, empresa: str) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT e.periodo, e.fecha, r.resultado_eva FROM evaluaciones e LEFT JOIN resultados_cuantitativos r ON e.id = r.evaluacion_id WHERE e.empresa = ? ORDER BY e.fecha DESC", 
                (empresa,)
            )
            return [{"periodo": row[0], "fecha": row[1], "eva": row[2] or 0.0} for row in cursor.fetchall()]

    def get_full_state(self, empresa: str, periodo: str) -> Optional[Dict[str, Any]]:
        """Recupera el estado unificando las tablas para re-hidratar el AgentState mínimo viable para la UI."""
        with sqlite3.connect(self.db_path) as conn:
            # Main ID
            cursor = conn.execute("SELECT id FROM evaluaciones WHERE empresa = ? AND periodo = ?", (empresa, periodo))
            row = cursor.fetchone()
            if not row: return None
            eval_id = row[0]
            
            state = {
                "empresa": empresa,
                "periodo": periodo
            }
            
            # Resultados Cuantitativos
            cr = conn.execute("SELECT ebit, nopat, capital_invertido, cargo_capital, resultado_eva, wacc_valor, wacc_fuente FROM resultados_cuantitativos WHERE evaluacion_id = ?", (eval_id,))
            r_row = cr.fetchone()
            if r_row:
                state["ebit_calculado"] = r_row[0]
                state["nopat_calculado"] = r_row[1]
                state["capital_invertido_calculado"] = r_row[2]
                state["cargo_capital_calculado"] = r_row[3]
                state["resultado_eva_calculado"] = r_row[4]
                state["wacc_valor"] = r_row[5]
                state["wacc_fuente"] = r_row[6]
            
            # Consolidación final LLM
            cl = conn.execute("SELECT sintesis, acuerdos, desacuerdos, pendientes, recomendacion FROM consolidacion_final WHERE evaluacion_id = ?", (eval_id,))
            c_row = cl.fetchone()
            if c_row:
                state["consolidacion_llm3"] = {
                    "sintesis": c_row[0],
                    "acuerdos": json.loads(c_row[1]) if c_row[1] else [],
                    "desacuerdos": json.loads(c_row[2]) if c_row[2] else [],
                    "pendientes": json.loads(c_row[3]) if c_row[3] else [],
                    "recomendacion": c_row[4]
                }
            
            # Documento Generado
            cd = conn.execute("SELECT ruta_word FROM documento_generado WHERE evaluacion_id = ?", (eval_id,))
            d_row = cd.fetchone()
            if d_row:
                state["ruta_word"] = d_row[0]
                
            return state
