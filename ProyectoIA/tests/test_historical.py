"""
Pruebas con datos históricos H1, H2, H3 (Sección 6.1).
Ejecuta el modelo Chronos-Bolt Tiny sobre los 3 cortes históricos,
calcula la referencia habitual, entradas difusas, prioridad Sugeno,
y compara el error absoluto con la última lectura disponible (Naive baseline).
"""

import sys
import os
import pandas as pd
import numpy as np

# Asegurar importación de src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.data_loader import EnergyDataLoader
from src.forecaster import ChronosBoltForecaster
from src.fuzzy_sugeno import FuzzySugenoPrioritySystem
from src.cfe_rules import CFERecommendationEngine


def run_historical_tests():
    data_loader = EnergyDataLoader("data/energydata_complete.csv")
    forecaster = ChronosBoltForecaster()
    fuzzy = FuzzySugenoPrioritySystem()
    cfe = CFERecommendationEngine()

    test_cases = [
        {
            "id": "H1",
            "name": "H1 · Mañana",
            "cutoff": "2016-02-15 06:50:00",
            "target": "2016-02-15 07:00:00"
        },
        {
            "id": "H2",
            "name": "H2 · Mediodía",
            "cutoff": "2016-03-15 13:50:00",
            "target": "2016-03-15 14:00:00"
        },
        {
            "id": "H3",
            "name": "H3 · Tarde",
            "cutoff": "2016-04-15 18:40:00",
            "target": "2016-04-15 18:50:00"
        }
    ]

    results = []

    print("=" * 95)
    print("EJECUCIÓN DE PRUEBAS HISTÓRICAS H1 - H3 (SECCIÓN 6.1)")
    print("=" * 95)

    for tc in test_cases:
        print(f"\n>>> Procesando {tc['name']}...")
        print(f"    Última disponible: {tc['cutoff']} | Objetivo: {tc['target']}")

        # 1. Obtener datos, 144 lecturas y referencia
        info = data_loader.get_slice_and_reference(tc['cutoff'])
        if not info["valid"]:
            print(f"    ERROR: {info['error']}")
            continue

        actual_reading = info["actual_reading_wh"]
        last_reading = info["last_reading_wh"]
        reference = info["reference_wh"]

        # 2. Pronóstico con Chronos-Bolt Tiny
        forecast = forecaster.forecast_quantiles(info["series_144_wh"])
        p10 = forecast["P10"]
        p50 = forecast["P50"]
        p90 = forecast["P90"]

        # 3. Entradas de Sugeno
        if reference is not None and reference > 0:
            exceso_pct = max(0.0, (p50 - reference) / reference * 100.0)
            amplitud_pct = (p90 - p10) / reference * 100.0
            fuzzy_res = fuzzy.evaluate(exceso_pct, amplitud_pct)
            prioridad = fuzzy_res["priority_score"]
            categoria = fuzzy_res["priority_category"]
            reglas_activadas = ", ".join([f"{r['id']}(w={r['strength_w']})" for r in fuzzy_res["active_rules"]])
        else:
            exceso_pct = None
            amplitud_pct = None
            fuzzy_res = None
            prioridad = "Sin calcular"
            categoria = "N/A"
            reglas_activadas = "N/A"

        # 4. Cálculo de errores absolutos
        error_chronos = abs(p50 - actual_reading) if actual_reading is not None else None
        error_naive = abs(last_reading - actual_reading) if actual_reading is not None else None

        row = {
            "Caso": tc["id"],
            "Nombre": tc["name"],
            "Corte": tc["cutoff"],
            "Hora Objetivo": tc["target"],
            "P10": p10,
            "P50": p50,
            "P90": p90,
            "Referencia": reference,
            "Lectura Real": actual_reading,
            "Exceso (%)": round(exceso_pct, 2) if exceso_pct is not None else None,
            "Amplitud (%)": round(amplitud_pct, 2) if amplitud_pct is not None else None,
            "Prioridad": prioridad,
            "Categoría": categoria,
            "Reglas": reglas_activadas,
            "Error Chronos |P50 - Real| (Wh)": round(error_chronos, 2) if error_chronos is not None else None,
            "Última Lectura (Naive) (Wh)": last_reading,
            "Error Naive |Última - Real| (Wh)": round(error_naive, 2) if error_naive is not None else None
        }
        results.append(row)

        print(f"    Chronos P10/P50/P90: {p10} / {p50} / {p90} Wh")
        print(f"    Consumo habitual (mediana 14 días): {reference} Wh (basado en {info['reference_readings_count']} lecturas previas)")
        print(f"    Lectura Real: {actual_reading} Wh | Última disponible: {last_reading} Wh")
        print(f"    Exceso: {row['Exceso (%)']} % | Amplitud: {row['Amplitud (%)']} %")
        print(f"    Prioridad: {prioridad} ({categoria}) | Reglas activadas: {reglas_activadas}")
        print(f"    Error absoluto Chronos |P50 - Real|: {row['Error Chronos |P50 - Real| (Wh)']} Wh")
        print(f"    Error absoluto Naive   |Última - Real|: {row['Error Naive |Última - Real| (Wh)']} Wh")

    # Resumen en DataFrame
    df_results = pd.DataFrame(results)
    print("\n" + "=" * 95)
    print("TABLA COMPARATIVA FINAL H1 - H3")
    print("=" * 95)
    print(df_results[["Caso", "P10", "P50", "P90", "Referencia", "Lectura Real", "Exceso (%)", "Amplitud (%)", "Prioridad", "Error Chronos |P50 - Real| (Wh)", "Error Naive |Última - Real| (Wh)"]].to_string(index=False))
    print("=" * 95)
    return df_results


if __name__ == "__main__":
    run_historical_tests()
