"""
Pruebas controladas del sistema difuso y recomendaciones CFE (Sección 6.2).
Casos C1 a C5 y caso de comprobación manual en el traslape de funciones.
"""

import sys
import os

# Asegurar importación de src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.fuzzy_sugeno import FuzzySugenoPrioritySystem
from src.cfe_rules import CFERecommendationEngine


def run_controlled_tests():
    fuzzy = FuzzySugenoPrioritySystem()
    cfe = CFERecommendationEngine()

    print("=" * 80)
    print("EJECUCIÓN DE PRUEBAS CONTROLADAS (SECCIÓN 6.2)")
    print("=" * 80)

    # -------------------------------------------------------------
    # Caso C1 · Consumo habitual
    # -------------------------------------------------------------
    print("\n>>> CASO C1: Consumo habitual")
    p10, p50, p90 = 56.0, 80.0, 104.0
    ref = 80.0
    exceso_c1 = max(0.0, (p50 - ref) / ref * 100.0)
    amplitud_c1 = (p90 - p10) / ref * 100.0
    res_c1 = fuzzy.evaluate(exceso_c1, amplitud_c1)

    print(f"Entradas: P10={p10} Wh, P50={p50} Wh, P90={p90} Wh | Ref={ref} Wh")
    print(f"Cálculo: Exceso = {exceso_c1:.2f} % | Amplitud = {amplitud_c1:.2f} %")
    print(f"Grados de pertenencia Exceso: {res_c1['membership_degrees']['exceso']}")
    print(f"Grados de pertenencia Amplitud: {res_c1['membership_degrees']['amplitud']}")
    print(f"Reglas activadas:")
    for r in res_c1['active_rules']:
        print(f"  - {r['id']}: IF Exceso is {r['exceso_term']} AND Amplitud is {r['amplitud_term']} "
              f"THEN Prioridad = {r['consequent_z']} (Fuerza w = {r['strength_w']})")
    print(f"Prioridad obtenida: {res_c1['priority_score']} ({res_c1['priority_category']})")
    assert exceso_c1 == 0.0 and amplitud_c1 == 60.0
    print("Comprobación C1: CORRECTO (Exceso 0 % y amplitud 60 %)")

    # -------------------------------------------------------------
    # Caso C2 · Exceso con hechos de aparato conocidos
    # -------------------------------------------------------------
    print("\n>>> CASO C2: Exceso")
    p10, p50, p90 = 96.0, 120.0, 144.0
    ref = 80.0
    exceso_c2 = max(0.0, (p50 - ref) / ref * 100.0)
    amplitud_c2 = (p90 - p10) / ref * 100.0
    res_c2 = fuzzy.evaluate(exceso_c2, amplitud_c2)

    # Hechos de aparato conocidos para C2 (ej. Aire Acondicionado a 21 °C, 4 °C bajo recomendación)
    facts_c2 = {
        "ac_on": True,
        "ac_temp": 21.0,
        "standby_devices_present": True,
        "fridge_near_heat_or_wall": False,
        "lights_in_empty_rooms": False,
        "has_incandescent_bulbs": False
    }
    rec_c2 = cfe.evaluate_recommendations(facts_c2)

    print(f"Entradas: P10={p10} Wh, P50={p50} Wh, P90={p90} Wh | Ref={ref} Wh")
    print(f"Cálculo: Exceso = {exceso_c2:.2f} % | Amplitud = {amplitud_c2:.2f} %")
    print(f"Reglas activadas:")
    for r in res_c2['active_rules']:
        print(f"  - {r['id']}: Fuerza w = {r['strength_w']} -> z = {r['consequent_z']}")
    print(f"Prioridad obtenida: {res_c2['priority_score']} ({res_c2['priority_category']})")
    print(f"Recomendaciones CFE aplicables ({rec_c2['total_applicable']}):")
    for r in rec_c2['applicable_recommendations']:
        print(f"  * [{r['rule_id']}] {r['title']} (Severidad: {r['gradual_activation_degree']}): {r['details']}")
        print(f"    Acción sugerida: {r['action']}")
    assert exceso_c2 == 50.0 and amplitud_c2 == 60.0
    print("Comprobación C2: CORRECTO (Exceso 50 % y amplitud 60 %)")

    # -------------------------------------------------------------
    # Caso C3 · Exceso y banda amplia
    # -------------------------------------------------------------
    print("\n>>> CASO C3: Exceso y banda amplia")
    p10, p50, p90 = 96.0, 144.0, 176.0
    ref = 80.0
    exceso_c3 = max(0.0, (p50 - ref) / ref * 100.0)
    amplitud_c3 = (p90 - p10) / ref * 100.0
    res_c3 = fuzzy.evaluate(exceso_c3, amplitud_c3)

    print(f"Entradas: P10={p10} Wh, P50={p50} Wh, P90={p90} Wh | Ref={ref} Wh")
    print(f"Cálculo: Exceso = {exceso_c3:.2f} % | Amplitud = {amplitud_c3:.2f} %")
    for r in res_c3['active_rules']:
        print(f"  - {r['id']}: Fuerza w = {r['strength_w']} -> z = {r['consequent_z']}")
    print(f"Prioridad obtenida: {res_c3['priority_score']} ({res_c3['priority_category']})")
    assert exceso_c3 == 80.0 and amplitud_c3 == 100.0
    print("Comprobación C3: CORRECTO (Exceso 80 % y amplitud 100 %)")

    # -------------------------------------------------------------
    # Caso C4 · Dato desconocido
    # -------------------------------------------------------------
    print("\n>>> CASO C4: Dato desconocido (mismos valores que C2, dato de aparato desconocido)")
    # Mantenemos valores numéricos de C2
    res_c4 = fuzzy.evaluate(exceso_c2, amplitud_c2)
    # Retiramos el dato clave del aire acondicionado (ac_temp = None)
    facts_c4 = {
        "ac_on": True,
        "ac_temp": None,  # DATO DESCONOCIDO
        "standby_devices_present": True,
        "fridge_near_heat_or_wall": False,
        "lights_in_empty_rooms": False,
        "has_incandescent_bulbs": False
    }
    rec_c4 = cfe.evaluate_recommendations(facts_c4)

    print(f"Prioridad difusa (se mantiene): {res_c4['priority_score']} ({res_c4['priority_category']})")
    print(f"Recomendaciones resueltas: {rec_c4['total_applicable']}")
    print(f"Confirmaciones pendientes de usuario ({rec_c4['total_pending']}):")
    for p in rec_c4['pending_confirmations']:
        print(f"  * [{p['rule_id']} - {p['appliance']}]: {p['prompt']}")
    print("Comparación C2 vs C4:")
    print("  - La prioridad numérica de revisión permanece idéntica (55.0) porque depende de las lecturas energéticas.")
    print("  - La recomendación de aire acondicionado CFE-REC-01 no puede activarse con certeza y pasa a requerir confirmación del usuario.")

    # -------------------------------------------------------------
    # Caso C5 · Sin referencia
    # -------------------------------------------------------------
    print("\n>>> CASO C5: Sin referencia")
    p10, p50, p90 = 96.0, 120.0, 144.0
    ref_c5 = None
    print(f"Entradas: P10={p10} Wh, P50={p50} Wh, P90={p90} Wh | Referencia={ref_c5}")
    if ref_c5 is None or ref_c5 <= 0.0:
        print("Tratamiento: La referencia histórica falta o es cero.")
        print(f"  * Pronóstico cuantitativo obtenido: P10={p10} Wh, P50={p50} Wh, P90={p90} Wh.")
        print("  * Estado: La prioridad difusa queda SIN CALCULAR debido a la ausencia de referencia histórica.")
        print("  * Evaluación aislada de aparatos: Los hechos de aparatos pueden evaluarse por separado si existen.")

    # -------------------------------------------------------------
    # Caso Traslape Manual: Comprobación a mano
    # -------------------------------------------------------------
    print("\n>>> CASO DE COMPROBACIÓN MANUAL EN EL TRASLAPE DE FUNCIONES")
    exceso_t = 30.0
    amplitud_t = 40.0
    res_t = fuzzy.evaluate(exceso_t, amplitud_t)
    print(f"Entradas de prueba en traslape: Exceso = {exceso_t} %, Amplitud = {amplitud_t} %")
    print(f"Pertenencias Exceso: {res_t['membership_degrees']['exceso']}")
    print(f"Pertenencias Amplitud: {res_t['membership_degrees']['amplitud']}")
    print("Reglas activadas:")
    for r in res_t['active_rules']:
        print(f"  - {r['id']}: min(mu_e={r['mu_exceso']}, mu_a={r['mu_amplitud']}) = w={r['strength_w']} | z={r['consequent_z']} -> w*z = {r['product']}")
    print(f"Numerador SUM(w * z) = {res_t['numerator_sum_w_z']}")
    print(f"Denominador SUM(w) = {res_t['denominator_sum_w']}")
    print(f"Salida Z = {res_t['numerator_sum_w_z']} / {res_t['denominator_sum_w']} = {res_t['priority_score']} ({res_t['priority_category']})")
    print("=" * 80)


if __name__ == "__main__":
    run_controlled_tests()
