import pandas as pd
from typing import Dict, List, Union, Optional
import os

class ExcelLoader:
    """
    Servicio de bajo nivel para la carga física de archivos Excel.
    Soporta .xlsx y .xls.
    """
    
    @staticmethod
    def load_files(file_paths: List[str]) -> Dict[str, pd.DataFrame]:
        """
        Lee una lista de archivos y devuelve un diccionario de DataFrames
        indexado por 'NombreArchivo_NombreHoja'.
        """
        all_data = {}
        
        for path in file_paths:
            if not os.path.exists(path):
                raise FileNotFoundError(f"El archivo no existe: {path}")
            
            if not (path.endswith('.xlsx') or path.endswith('.xls')):
                raise ValueError(f"Formato de archivo no soportado: {path}")

            # Cargar todas las hojas del archivo
            excel_file = pd.ExcelFile(path)
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(path, sheet_name=sheet_name)
                # Limpiar filas y columnas completamente vacías
                df = df.dropna(how='all').dropna(axis=1, how='all')
                key = f"{os.path.basename(path)}|{sheet_name}"
                all_data[key] = df
        
        return all_data
