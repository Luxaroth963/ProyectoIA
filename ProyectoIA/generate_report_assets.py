"""
Generador de gráficos y activos para el reporte:
1. Gráfica de funciones de pertenencia de Exceso (Bajo, Medio, Alto).
2. Gráfica de funciones de pertenencia de Amplitud (Estrecha, Media, Amplia).
3. Superficie de control 3D del sistema Sugeno de orden cero (Prioridad vs Exceso vs Amplitud).
4. Gráfico comparativo de pronósticos históricos H1-H3 vs Naive vs Real.
"""

import os
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from src.fuzzy_sugeno import FuzzySugenoPrioritySystem

ASSETS_DIR = "assets"
os.makedirs(ASSETS_DIR, exist_ok=True)

fuzzy = FuzzySugenoPrioritySystem()

# 1. Gráfica de Funciones de Pertenencia - Exceso (%)
def plot_mf_exceso():
    x = np.linspace(0, 120, 500)
    y_bajo = [fuzzy.fuzzify_exceso(val)["Bajo"] for val in x]
    y_medio = [fuzzy.fuzzify_exceso(val)["Medio"] for val in x]
    y_alto = [fuzzy.fuzzify_exceso(val)["Alto"] for val in x]

    plt.figure(figsize=(9, 4.5), dpi=300)
    plt.plot(x, y_bajo, label="Bajo [0, 0, 20, 40]", color="#1f77b4", linewidth=2.5)
    plt.plot(x, y_medio, label="Medio [20, 50, 80]", color="#ff7f0e", linewidth=2.5)
    plt.plot(x, y_alto, label="Alto [60, 80, inf, inf]", color="#d62728", linewidth=2.5)

    plt.title("Funciones de Pertenencia: Exceso de Consumo (%)", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Exceso (%) respecto al consumo habitual", fontsize=11)
    plt.ylabel("Grado de pertenencia (μ)", fontsize=11)
    plt.ylim(-0.05, 1.05)
    plt.xlim(0, 120)
    plt.axvline(20, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(40, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(50, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(60, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(80, color='gray', linestyle=':', alpha=0.6)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(loc="center right", frameon=True, fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "mf_exceso.png")
    plt.savefig(out_path)
    plt.close()
    print(f"Gráfica guardada: {out_path}")

# 2. Gráfica de Funciones de Pertenencia - Amplitud (%)
def plot_mf_amplitud():
    x = np.linspace(0, 140, 500)
    y_estrecha = [fuzzy.fuzzify_amplitud(val)["Estrecha"] for val in x]
    y_media = [fuzzy.fuzzify_amplitud(val)["Media"] for val in x]
    y_amplia = [fuzzy.fuzzify_amplitud(val)["Amplia"] for val in x]

    plt.figure(figsize=(9, 4.5), dpi=300)
    plt.plot(x, y_estrecha, label="Estrecha [0, 0, 30, 50]", color="#2ca02c", linewidth=2.5)
    plt.plot(x, y_media, label="Media [30, 60, 90]", color="#9467bd", linewidth=2.5)
    plt.plot(x, y_amplia, label="Amplia [70, 90, inf, inf]", color="#8c564b", linewidth=2.5)

    plt.title("Funciones de Pertenencia: Amplitud Relativa de Banda (%)", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Amplitud Relativa (%) = (P90 - P10) ÷ Referencia × 100", fontsize=11)
    plt.ylabel("Grado de pertenencia (μ)", fontsize=11)
    plt.ylim(-0.05, 1.05)
    plt.xlim(0, 140)
    plt.axvline(30, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(50, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(60, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(70, color='gray', linestyle=':', alpha=0.6)
    plt.axvline(90, color='gray', linestyle=':', alpha=0.6)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(loc="center right", frameon=True, fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "mf_amplitud.png")
    plt.savefig(out_path)
    plt.close()
    print(f"Gráfica guardada: {out_path}")

# 3. Superficie 3D de Inferencia Sugeno
def plot_surface_3d():
    exceso_vals = np.linspace(0, 100, 40)
    amplitud_vals = np.linspace(0, 120, 40)
    E, A = np.meshgrid(exceso_vals, amplitud_vals)
    Z = np.zeros_like(E)

    for i in range(E.shape[0]):
        for j in range(E.shape[1]):
            res = fuzzy.evaluate(E[i, j], A[i, j])
            Z[i, j] = res["priority_score"]

    fig = plt.figure(figsize=(10, 6.5), dpi=300)
    ax = fig.add_subplot(111, projection='3d')
    surf = ax.plot_surface(E, A, Z, cmap='viridis', edgecolor='none', alpha=0.9)

    ax.set_title("Superficie de Control Sugeno (Orden Cero)\nPrioridad vs Exceso vs Amplitud", fontsize=13, fontweight='bold', pad=15)
    ax.set_xlabel("Exceso (%)", fontsize=10, labelpad=10)
    ax.set_ylabel("Amplitud (%)", fontsize=10, labelpad=10)
    ax.set_zlabel("Prioridad (0-100)", fontsize=10, labelpad=10)
    ax.set_zlim(0, 105)
    fig.colorbar(surf, ax=ax, shrink=0.5, aspect=10, pad=0.1, label="Prioridad de Verificación")
    ax.view_init(elev=28, azim=225)
    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "superficie_sugeno_3d.png")
    plt.savefig(out_path)
    plt.close()
    print(f"Superficie guardada: {out_path}")

# 4. Gráfico de Comparación Histórica H1-H3
def plot_historical_comparison():
    casos = ["H1 (Mañana)", "H2 (Mediodía)", "H3 (Tarde)"]
    error_chronos = [32.35, 3.59, 11.31]
    error_naive = [40.00, 0.00, 0.00]

    x = np.arange(len(casos))
    width = 0.35

    plt.figure(figsize=(8, 4.8), dpi=300)
    plt.bar(x - width/2, error_chronos, width, label="Chronos-Bolt Tiny |P50 - Real|", color="#1f77b4")
    plt.bar(x + width/2, error_naive, width, label="Naive Baseline |Última - Real|", color="#ff7f0e")

    for i in range(len(casos)):
        plt.text(x[i] - width/2, error_chronos[i] + 0.8, f"{error_chronos[i]:.2f}", ha="center", fontsize=9, fontweight="bold")
        plt.text(x[i] + width/2, error_naive[i] + 0.8, f"{error_naive[i]:.2f}", ha="center", fontsize=9, fontweight="bold")

    plt.title("Comparativa de Error Absoluto: Chronos-Bolt vs Naive Baseline", fontsize=13, fontweight="bold", pad=12)
    plt.ylabel("Error Absoluto (Wh)", fontsize=11)
    plt.xticks(x, casos, fontsize=10)
    plt.ylim(0, 48)
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    plt.legend(frameon=True, fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(ASSETS_DIR, "comparativa_errores_h1_h3.png")
    plt.savefig(out_path)
    plt.close()
    print(f"Comparativa guardada: {out_path}")

if __name__ == "__main__":
    plot_mf_exceso()
    plot_mf_amplitud()
    plot_surface_3d()
    plot_historical_comparison()
    print("Todos los activos gráficos fueron generados con éxito.")
