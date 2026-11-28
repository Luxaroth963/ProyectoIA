"""
Módulo de Integración del Pipeline Completo:
Datos -> Pronóstico Chronos-Bolt Tiny -> Lógica Difusa Sugeno -> Recomendaciones CFE.
"""

from typing import Dict, Any, Optional
import pandas as pd
from src.data_loader import EnergyDataLoader
from src.forecaster import ChronosBoltForecaster
from src.fuzzy_sugeno import FuzzySugenoPrioritySystem
from src.cfe_rules import CFERecommendationEngine


class EnergyDiagnosticPipeline:
    def __init__(self, csv_path: str = "data/energydata_complete.csv", load_model: bool = True):
        self.data_loader = EnergyDataLoader(csv_path)
        self.fuzzy_system = FuzzySugenoPrioritySystem()
        self.cfe_engine = CFERecommendationEngine()
        self.forecaster = ChronosBoltForecaster() if load_model else None

    def diagnose_from_cutoff(self, cutoff_str: str, user_facts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ejecuta el diagnóstico completo a partir de una fecha de corte en el dataset.
        """
        # 1. Obtención de datos y validaciones
        slice_info = self.data_loader.get_slice_and_reference(cutoff_str)
        if not slice_info["valid"]:
            return {
                "status": "error",
                "message": slice_info["error"]
            }

        # 2. Generación del pronóstico
        if self.forecaster is None:
            self.forecaster = ChronosBoltForecaster()
            
        forecast = self.forecaster.forecast_quantiles(slice_info["series_144_wh"])
        p10 = forecast["P10"]
        p50 = forecast["P50"]
        p90 = forecast["P90"]
        ref = slice_info["reference_wh"]
        actual = slice_info["actual_reading_wh"]
        last = slice_info["last_reading_wh"]

        # 3. Diagnóstico difuso y CFE
        diag = self.diagnose_from_values(p10, p50, p90, ref, user_facts)
        diag["status"] = "success"
        diag["cutoff_date"] = str(slice_info["cutoff_date"])
        diag["target_date"] = str(slice_info["target_date"])
        diag["last_reading_wh"] = last
        diag["actual_reading_wh"] = actual
        
        # Errores absolutos si existe valor real
        if actual is not None:
            diag["error_chronos_wh"] = round(abs(p50 - actual), 2)
            diag["error_naive_wh"] = round(abs(last - actual), 2)
        else:
            diag["error_chronos_wh"] = None
            diag["error_naive_wh"] = None

        return diag

    def diagnose_from_values(self, p10: float, p50: float, p90: float, 
                             reference: Optional[float], 
                             user_facts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Ejecuta el diagnóstico a partir de valores directos de pronóstico y referencia.
        """
        user_facts = user_facts or {}
        
        # Validación de referencia
        if reference is None or reference <= 0.0:
            fuzzy_diag = {
                "calculated": False,
                "reason": "La referencia habitual falta o es cero. La prioridad difusa queda sin calcular.",
                "priority_score": None,
                "priority_category": "Sin calcular",
                "active_rules": []
            }
            exceso_pct = None
            amplitud_pct = None
        else:
            exceso_pct = max(0.0, (p50 - reference) / reference * 100.0)
            amplitud_pct = (p90 - p10) / reference * 100.0
            fuzzy_eval = self.fuzzy_system.evaluate(exceso_pct, amplitud_pct)
            fuzzy_diag = {
                "calculated": True,
                "exceso_pct": round(exceso_pct, 2),
                "amplitud_pct": round(amplitud_pct, 2),
                "membership_degrees": fuzzy_eval["membership_degrees"],
                "active_rules": fuzzy_eval["active_rules"],
                "numerator_sum": fuzzy_eval["numerator_sum_w_z"],
                "denominator_sum": fuzzy_eval["denominator_sum_w"],
                "priority_score": fuzzy_eval["priority_score"],
                "priority_category": fuzzy_eval["priority_category"]
            }

        # Evaluación de reglas CFE
        cfe_diag = self.cfe_engine.evaluate_recommendations(user_facts)

        return {
            "quantiles": {"P10": p10, "P50": p50, "P90": p90},
            "reference_wh": reference,
            "fuzzy_diagnosis": fuzzy_diag,
            "cfe_recommendations": cfe_diag
        }
