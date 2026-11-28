"""
Aplicación Interactiva por Consola para Diagnóstico del Consumo Eléctrico con Lógica Difusa.
Inteligencia Artificial - TecNM Campus Culiacán.
"""

import sys
import os

# Asegurar importaciones
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from src.pipeline import EnergyDiagnosticPipeline
from tests.test_controlled import run_controlled_tests
from tests.test_historical import run_historical_tests


def print_banner():
    print("=" * 80)
    print(" TECNOLÓGICO NACIONAL DE MÉXICO · CAMPUS CULIACÁN")
    print(" Sistema Inteligente de Diagnóstico del Consumo Eléctrico con Lógica Difusa")
    print(" Pronóstico: Chronos-Bolt Tiny (Hugging Face) | Motor Difuso: Sugeno Orden 0")
    print(" Recomendaciones: Publicaciones Oficiales CFE")
    print("=" * 80)


def print_diagnostic_result(diag: dict):
    print("\n" + "-" * 75)
    print(" RESULTADO DEL DIAGNÓSTICO ENERGÉTICO")
    print("-" * 75)
    if "cutoff_date" in diag:
        print(f"• Fecha de corte: {diag['cutoff_date']}")
        print(f"• Intervalo a pronosticar: {diag['target_date']}")
        print(f"• Última lectura observada (Naive): {diag['last_reading_wh']} Wh")
        if diag.get('actual_reading_wh') is not None:
            print(f"• Lectura real observada: {diag['actual_reading_wh']} Wh")
            print(f"• Error Absoluto Chronos |P50 - Real|: {diag['error_chronos_wh']} Wh")
            print(f"• Error Absoluto Naive   |Última - Real|: {diag['error_naive_wh']} Wh")

    q = diag["quantiles"]
    print(f"\n1. PRONÓSTICO CHRONOS-BOLT TINY:")
    print(f"   - Límite inferior (P10): {q['P10']} Wh")
    print(f"   - Pronóstico central (P50): {q['P50']} Wh")
    print(f"   - Límite superior (P90): {q['P90']} Wh")
    print(f"   - Amplitud absoluta de banda (P90 - P10): {round(q['P90'] - q['P10'], 2)} Wh")
    print(f"   - Consumo Habitual de Referencia: {diag['reference_wh']} Wh")

    fd = diag["fuzzy_diagnosis"]
    print(f"\n2. SISTEMA DIFUSO DE SUGENO (ORDEN CERO):")
    if not fd["calculated"]:
        print(f"   [AVISO] {fd['reason']}")
    else:
        print(f"   - Exceso Relativo: {fd['exceso_pct']} %")
        print(f"   - Amplitud Relativa de Banda: {fd['amplitud_pct']} %")
        print(f"   - Grados de pertenencia Exceso: {fd['membership_degrees']['exceso']}")
        print(f"   - Grados de pertenencia Amplitud: {fd['membership_degrees']['amplitud']}")
        print("   - Reglas Sugeno activadas:")
        for r in fd["active_rules"]:
            print(f"     * [{r['id']}] IF Exceso={r['exceso_term']} AND Amplitud={r['amplitud_term']} "
                  f"THEN Prioridad={r['consequent_z']} | Fuerza (w)={r['strength_w']}")
        print(f"   - Salida Ponderada: {fd['numerator_sum']} / {fd['denominator_sum']}")
        print(f"   >>> PRIORIDAD DE VERIFICACIÓN: {fd['priority_score']} / 100 ({fd['priority_category']}) <<<")

    cfe = diag["cfe_recommendations"]
    print(f"\n3. RECOMENDACIONES DE AHORRO CFE:")
    if cfe["total_applicable"] == 0 and cfe["total_pending"] == 0:
        print("   No se registraron condiciones anómalas en los aparatos reportados.")
    else:
        for r in cfe["applicable_recommendations"]:
            print(f"\n   [*] {r['title']} [Impacto: {r['estimated_impact']}]")
            print(f"       Fuente: {r['source']}")
            print(f"       Diagnóstico: {r['details']}")
            print(f"       Acción sugerida: {r['action']}")

        if cfe["total_pending"] > 0:
            print(f"\n   [?] CONFIRMACIONES PENDIENTES DEL USUARIO ({cfe['total_pending']}):")
            for p in cfe["pending_confirmations"]:
                print(f"       • [{p['appliance']}]: {p['prompt']}")
    print("-" * 75 + "\n")


def interactive_diagnosis(pipeline: EnergyDiagnosticPipeline):
    print("\n--- NUEVA CONSULTA INTERACTIVA ---")
    print("Seleccione modo de entrada:")
    print("1. Ingresar fecha de corte del histórico (ej. 2016-02-15 06:50:00)")
    print("2. Ingresar valores numéricos directos (P10, P50, P90 y Referencia)")
    choice = input("Opción (1/2): ").strip()

    user_facts = {}
    print("\n--- DATOS DE HÁBITOS Y APARATOS EN EL HOGAR ---")
    # Pregunta Aire Acondicionado
    ac_ans = input("¿El aire acondicionado está encendido? (s/n/desconocido): ").strip().lower()
    if ac_ans in ['s', 'si', 'sí', 'y']:
        user_facts['ac_on'] = True
        temp_ans = input("¿A qué temperatura (°C) está configurado el termostato? (ej. 22 o 'd' para desconocido): ").strip().lower()
        if temp_ans in ['d', 'desconocido', '']:
            user_facts['ac_temp'] = None
        else:
            try:
                user_facts['ac_temp'] = float(temp_ans)
            except ValueError:
                user_facts['ac_temp'] = None
    elif ac_ans in ['n', 'no']:
        user_facts['ac_on'] = False
        user_facts['ac_temp'] = None
    else:
        user_facts['ac_on'] = None
        user_facts['ac_temp'] = None

    # Pregunta Standby
    sb_ans = input("¿Tiene aparatos (TV, consolas, cargadores) en modo de espera/standby? (s/n/desconocido): ").strip().lower()
    if sb_ans in ['s', 'si', 'sí', 'y']:
        user_facts['standby_devices_present'] = True
    elif sb_ans in ['n', 'no']:
        user_facts['standby_devices_present'] = False
    else:
        user_facts['standby_devices_present'] = None

    # Pregunta Refrigerador
    ref_ans = input("¿El refrigerador está a menos de 10 cm del muro o cerca de la estufa? (s/n/desconocido): ").strip().lower()
    if ref_ans in ['s', 'si', 'sí', 'y']:
        user_facts['fridge_near_heat_or_wall'] = True
    elif ref_ans in ['n', 'no']:
        user_facts['fridge_near_heat_or_wall'] = False
    else:
        user_facts['fridge_near_heat_or_wall'] = None

    # Pregunta Luces
    lit_ans = input("¿Hay focos encendidos en habitaciones vacías? (s/n/desconocido): ").strip().lower()
    if lit_ans in ['s', 'si', 'sí', 'y']:
        user_facts['lights_in_empty_rooms'] = True
    elif lit_ans in ['n', 'no']:
        user_facts['lights_in_empty_rooms'] = False
    else:
        user_facts['lights_in_empty_rooms'] = None

    if choice == '1':
        cutoff = input("\nIngrese la fecha y hora de corte (formato AAAA-MM-DD HH:MM:SS): ").strip()
        if not cutoff:
            cutoff = "2016-02-15 06:50:00"
            print(f"Usando fecha por defecto: {cutoff}")
        print("Procesando pronóstico y diagnóstico...")
        diag = pipeline.diagnose_from_cutoff(cutoff, user_facts)
        if diag.get("status") == "error":
            print(f"Error: {diag['message']}")
        else:
            print_diagnostic_result(diag)
    else:
        try:
            p10 = float(input("Ingrese P10 (Wh): "))
            p50 = float(input("Ingrese P50 (Wh): "))
            p90 = float(input("Ingrese P90 (Wh): "))
            ref_str = input("Ingrese Referencia Habitual en Wh (o presione Enter si no tiene dato): ").strip()
            ref = float(ref_str) if ref_str else None
        except ValueError:
            print("Entrada inválida.")
            return

        diag = pipeline.diagnose_from_values(p10, p50, p90, ref, user_facts)
        print_diagnostic_result(diag)


def main():
    print_banner()
    pipeline = EnergyDiagnosticPipeline(load_model=True)

    while True:
        print("\nMENÚ PRINCIPAL:")
        print("1. Ejecutar Pruebas Históricas H1, H2 y H3 (Chronos-Bolt vs Naive)")
        print("2. Ejecutar Pruebas Controladas C1 a C5 y Caso de Traslape Manual")
        print("3. Realizar Diagnóstico Personalizado Interactivo")
        print("4. Generar Activos y Gráficos del Reporte")
        print("5. Salir")
        opt = input("Seleccione una opción (1-5): ").strip()

        if opt == "1":
            run_historical_tests()
        elif opt == "2":
            run_controlled_tests()
        elif opt == "3":
            interactive_diagnosis(pipeline)
        elif opt == "4":
            import generate_report_assets
            generate_report_assets.plot_mf_exceso()
            generate_report_assets.plot_mf_amplitud()
            generate_report_assets.plot_surface_3d()
            generate_report_assets.plot_historical_comparison()
            print("Activos generados en carpeta /assets.")
        elif opt == "5":
            print("Saliendo del sistema...")
            break
        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()
