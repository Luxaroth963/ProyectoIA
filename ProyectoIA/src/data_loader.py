"""
Módulo de carga, validación y cálculo de referencias del conjunto de datos.
Dataset: Smart Home Appliance Energy Prediction (UCI / Hugging Face).
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Tuple, Dict, Any, Optional


class EnergyDataLoader:
    def __init__(self, csv_path: str = "data/energydata_complete.csv"):
        self.csv_path = csv_path
        self.df = None
        if os.path.exists(self.csv_path):
            self.load_data()

    def load_data(self) -> pd.DataFrame:
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Archivo no encontrado en {self.csv_path}")
        
        self.df = pd.read_csv(self.csv_path)
        # Asegurar formato datetime y ordenar cronológicamente
        self.df['date'] = pd.to_datetime(self.df['date'])
        self.df = self.df.sort_values('date').reset_index(drop=True)
        return self.df

    def get_slice_and_reference(self, cutoff_str: str) -> Dict[str, Any]:
        """
        Para un corte dado:
        1. Localizar la fila correspondiente a cutoff_str (última lectura disponible).
        2. Extraer las 144 lecturas consecutivas de 'Appliances' hasta ese momento (24 hrs).
        3. Verificar la continuidad de las 144 lecturas (intervalos estrictos de 10 min).
        4. Identificar el intervalo a pronosticar (cutoff + 10 min).
        5. Calcular la referencia: mediana de las lecturas de esa misma franja en los 14 días previos.
        6. Obtener la lectura real del intervalo pronosticado (para validación posterior).
        """
        if self.df is None:
            self.load_data()

        cutoff_dt = pd.to_datetime(cutoff_str)
        target_dt = cutoff_dt + timedelta(minutes=10)

        # Encontrar índice de corte
        cutoff_indices = self.df.index[self.df['date'] == cutoff_dt].tolist()
        if not cutoff_indices:
            # Buscar el corte más cercano si no es exacto
            raise ValueError(f"Fecha de corte {cutoff_str} no encontrada en el histórico.")
        
        idx_cutoff = cutoff_indices[0]

        # Verificar si hay 144 lecturas hacia atrás (incluyendo idx_cutoff)
        if idx_cutoff < 143:
            return {
                "valid": False,
                "error": "Historial insuficiente: menos de 144 lecturas disponibles antes del corte."
            }

        # Extraer las 144 lecturas consecutivas
        slice_144 = self.df.iloc[idx_cutoff - 143 : idx_cutoff + 1].copy()
        
        # Verificar continuidad (diferencia de 10 minutos entre cada lectura consecutiva)
        time_diffs = slice_144['date'].diff().dropna()
        is_continuous = (time_diffs == timedelta(minutes=10)).all()
        if not is_continuous:
            return {
                "valid": False,
                "error": "Discontinuidad temporal detectada en las 144 lecturas consecutivas."
            }

        last_reading_wh = float(slice_144.iloc[-1]['Appliances'])
        series_144_wh = slice_144['Appliances'].astype(float).values

        # Buscar lectura real del intervalo objetivo
        target_rows = self.df[self.df['date'] == target_dt]
        actual_reading_wh = float(target_rows.iloc[0]['Appliances']) if not target_rows.empty else None

        # Calcular consumo habitual (referencia):
        # Mediana de las lecturas de la misma franja horaria (target_dt.time()) en los 14 días anteriores.
        # Rango de fechas: desde target_dt - 14 días hasta cutoff_dt
        reference_readings = []
        missing_days = 0

        target_time = target_dt.time()
        for day_offset in range(1, 15):
            past_date = (target_dt - timedelta(days=day_offset))
            # Filtrar por fecha y hora exacta
            match = self.df[self.df['date'] == past_date]
            if not match.empty:
                reference_readings.append(float(match.iloc[0]['Appliances']))
            else:
                missing_days += 1

        if len(reference_readings) < 14:
            # Documentar si falta algún día
            pass

        if len(reference_readings) == 0:
            reference_wh = None
        else:
            reference_wh = float(np.median(reference_readings))

        return {
            "valid": True,
            "cutoff_date": cutoff_dt,
            "target_date": target_dt,
            "last_reading_wh": last_reading_wh,
            "series_144_wh": series_144_wh,
            "slice_df": slice_144,
            "reference_wh": reference_wh,
            "reference_readings_count": len(reference_readings),
            "reference_readings": reference_readings,
            "actual_reading_wh": actual_reading_wh
        }
