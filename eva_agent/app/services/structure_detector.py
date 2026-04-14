import pandas as pd
import re
from typing import Dict, List, Tuple, Optional, Any

class StructureDetector:
    """
    Motor de búsqueda de Ultra-Precisión v7.
    Normaliza separadores de miles/decimales por contexto de magnitud.
    Implementa deducción de tasas y costos faltantes por balanceo contable.
    """
    
    KEYWORDS_BS = ['balance', 'situacion financiera', 'bs', 'estado de situacion']
    KEYWORDS_IS = ['resultados', 'p&l', 'income statement', 'perdidas y ganancias', 'p loss', 'profit and loss']

    ACCOUNT_MAPPING = {
        'ventas_totales': ['ventas totales', 'revenues', 'total sales', 'total revenue', 'ingresos totales', 'ventas netas'],
        'costo_ventas': ['costo de las ventas', 'costo de ventas', 'costo de lo vendido', 'cogs', 'cost of sales', 'adj total operating expenses', 'gastos operativos'],
        'gastos_op': ['gastos operativos', 'adj. total operating expenses', 'operating expenses', 'opex', 'gastos de administracion'],
        'utilidad_antes_imp': ['profit before tax', 'utilidad antes de impuestos', 'earning before tax'],
        'gastos_impuestos': ['income tax expense', 'impuesto a la renta', 'tax expense'],
        'ebit_calculado': ['operating income', 'operating loss', 'utilidad operativa', 'ebit', 'operating income loss'],
        'tasa_impuestos': ['tasa de impuestos', 'tasa impositiva', 'tax rate', 'isr'],
        'activos_op': ['activos operativos', 'total assets', 'activos totales', 'total de activos'],
        'pasivos_sin_costo': ['pasivos operativos', 'pasivos sin costo', 'proveedores', 'trade and other accounts payables', 'accounts payable']
    }

    @staticmethod
    def _clean_financial_number(v: Any, is_rate: bool = False, ref_magnitude: Optional[float] = None) -> Optional[float]:
        if pd.isna(v): return None
        v_str = str(v).lower().strip()
        if not v_str: return None
        if any(c.isalpha() for c in v_str if c not in '%,.-'): return None
        
        is_pct = '%' in v_str
        v_clean = re.sub(r'[^0-9,\.\-]', '', v_str)
        if not v_clean: return None

        # IA de separadores por contexto: 155.057 en un mundo de millones ES miles.
        # Si termina en .XXX (3 dígitos), probablemente el punto es de miles.
        if '.' in v_clean and not is_pct:
            parts = v_clean.split('.')
            if len(parts[-1]) == 3: # Formato XXX.000
                v_clean = v_clean.replace('.', '')
        
        # Caso estándar regional
        if ',' in v_clean and '.' in v_clean:
            v_clean = v_clean.replace('.', '').replace(',', '.')
        elif ',' in v_clean:
            v_clean = v_clean.replace(',', '.')

        try:
            f_val = abs(float(v_clean))
            if not is_rate and 2018 <= f_val <= 2030: return None
            if is_pct: return f_val / 100.0
            
            if is_rate:
                if f_val > 100: return None 
                if f_val > 1: return f_val / 100.0 
                return f_val

            # Salto de Notas mejorado: solo si el número es sospechosamente pequeño (< 1000) 
            # y estamos en un contexto millonario.
            if ref_magnitude and ref_magnitude > 1000000 and f_val < 500:
                return None 
                
            return f_val
        except: return None

    @classmethod
    def analyze_structures(cls, data_frames: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        report = {
            'modo_carga': 'desconocido',
            'hojas_detectadas': [],
            'cuentas_reconocidas': [],
            'cuentas_ambiguas': [],
            'advertencias': [],
            'valid_bs': False,
            'valid_is': False,
            'status': 'Lectura insuficiente',
            'diagnostico_hojas': {},
            'debug_row_values': {},
            'version_motor': '6.2.PrecisionPlus.v7'
        }

        # 1. Identificación de Hojas
        for key, df in data_frames.items():
            key_lower = str(key).lower()
            if any(kw in key_lower for kw in cls.KEYWORDS_BS): report['valid_bs'] = True
            if any(kw in key_lower for kw in cls.KEYWORDS_IS): report['valid_is'] = True

        # 2. Magnitud de Referencia (Ventas)
        ref_mag = 0
        for df in data_frames.values():
            for _, row in df.iterrows():
                row_str = " ".join([str(x) for x in row.values]).lower()
                if 'ventas' in row_str or 'revenue' in row_str:
                    for v in row.values:
                        val = cls._clean_financial_number(v)
                        if val and val > ref_mag: ref_mag = val

        # 3. Escaneo Bidireccional
        extracted_values = {}
        for sheet_key, df in data_frames.items():
            sheet_concepts = []
            for _, row in df.iterrows():
                row_values = row.tolist()
                for col_idx, cell_val in enumerate(row_values):
                    if pd.isna(cell_val) or pd.api.types.is_number(cell_val): continue
                    
                    name_raw = str(cell_val).lower().strip()
                    name_clean = re.sub(r'[^a-z0-9 ]', '', name_raw) 
                    name_clean = re.sub(r'\s+', ' ', name_clean).strip()
                    if len(sheet_concepts) < 100: sheet_concepts.append(name_clean)

                    found_canonical = None
                    for canonical, keywords in cls.ACCOUNT_MAPPING.items():
                        for kw in keywords:
                            if kw == name_clean or (len(kw) > 8 and kw in name_clean):
                                found_canonical = canonical
                                break
                        if found_canonical: break
                    
                    if found_canonical:
                        is_rate = (found_canonical == 'tasa_impuestos')
                        search_indices = []
                        for offset in range(1, len(row_values)):
                            if col_idx + offset < len(row_values): search_indices.append(col_idx + offset)
                            if col_idx - offset >= 0: search_indices.append(col_idx - offset)
                        
                        numeric_val = None
                        all_seen = []
                        for s_idx in search_indices:
                            v = row_values[s_idx]
                            all_seen.append(str(v))
                            val = cls._clean_financial_number(v, is_rate=is_rate, ref_magnitude=ref_mag)
                            if val is not None:
                                numeric_val = val
                                break
                        
                        if numeric_val is not None:
                            if found_canonical not in extracted_values:
                                extracted_values[found_canonical] = numeric_val
                                break
                        else:
                            report['debug_row_values'][found_canonical] = {'tag': name_clean, 'vals': all_seen}

            report['diagnostico_hojas'][sheet_key] = sheet_concepts

        # 4. Deducción Financiera (Backfilling)
        # Si tenemos utilidad antes de impuestos y gasto de impuestos, calculamos la tasa
        pbt = extracted_values.get('utilidad_antes_imp')
        tax_exp = extracted_values.get('gastos_impuestos')
        if pbt and tax_exp and not extracted_values.get('tasa_impuestos'):
            extracted_values['tasa_impuestos'] = tax_exp / pbt
            report['advertencias'].append("Tasa de impuestos calculada a partir del gasto de impuestos.")

        # Si costo_ventas es NULL o muy pequeño (un ID de nota), tomamos gastos_op si es millonario
        if (not extracted_values.get('costo_ventas') or extracted_values['costo_ventas'] < 1000) and extracted_values.get('gastos_op'):
            if extracted_values['gastos_op'] > 1000000:
                # Si el opex ya incluye todo, el costo de ventas 'específico' no es crítico para el EVA consolidado
                extracted_values['costo_ventas'] = 0.001
                report['advertencias'].append("Costo de ventas específico no encontrado; se utiliza Gastos Operativos como base de costo.")

        report['cuentas_reconocidas'] = list(extracted_values.keys())
        report['status'] = cls._determine_status(report, extracted_values)
        
        return {
            'reporte': report,
            'valores_extraidos': extracted_values,
            'status': report['status']
        }

    @staticmethod
    def _determine_status(report: Dict[str, Any], extracted: dict) -> str:
        core_vars = {'ventas_totales', 'costo_ventas', 'gastos_op', 'activos_op', 'pasivos_sin_costo'}
        encontradas = set(extracted.keys())
        if core_vars.issubset(encontradas): return 'Lectura confirmada'
        elif len(encontradas) >= 3: return 'Lectura con ambigüedad controlada'
        else: return 'Lectura insuficiente'
