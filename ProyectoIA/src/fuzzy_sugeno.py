"""
Módulo del Sistema de Inferencia Difusa tipo Sugeno de Orden Cero.
Diagnóstico del consumo eléctrico - Inteligencia Artificial (TecNM Campus Culiacán).
"""

from typing import Dict, Tuple, List, Any


def trimf(x: float, a: float, b: float, c: float) -> float:
    """Función de pertenencia triangular."""
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    else:  # b < x < c
        return (c - x) / (c - b) if c != b else 1.0


def trapmf(x: float, a: float, b: float, c: float, d: float) -> float:
    """Función de pertenencia trapezoidal."""
    if x <= a or x >= d:
        return 0.0
    elif a < x < b:
        return (x - a) / (b - a) if b != a else 1.0
    elif b <= x <= c:
        return 1.0
    else:  # c < x < d
        return (d - x) / (d - c) if d != c else 1.0


class FuzzySugenoPrioritySystem:
    """
    Sistema Difuso Sugeno de orden cero para determinar la prioridad de revisión
    del consumo eléctrico agregado.
    
    Entradas:
    - Exceso (%): [0, inf)
    - Amplitud relativa (%): [0, inf)
    
    Salida:
    - Prioridad de verificación: [0, 100]
    """

    def __init__(self):
        # Definición de las 9 reglas Sugeno de orden cero
        # R(i): IF Exceso is A AND Amplitud is B THEN z = constante
        self.rules = [
            # Exceso Bajo (Consumo acorde o inferior al habitual)
            {
                "id": "R1",
                "exceso": "Bajo",
                "amplitud": "Estrecha",
                "consequent": 10.0,
                "justification": "Consumo normal con pronóstico de alta certeza. Prioridad mínima."
            },
            {
                "id": "R2",
                "exceso": "Bajo",
                "amplitud": "Media",
                "consequent": 20.0,
                "justification": "Consumo habitual con incertidumbre típica esperada. Prioridad baja."
            },
            {
                "id": "R3",
                "exceso": "Bajo",
                "amplitud": "Amplia",
                "consequent": 35.0,
                "justification": "Consumo promedio habitual, pero con banda predictiva amplia. Vigilancia preventiva baja-media."
            },
            # Exceso Medio (Consumo superior al habitual, posible anomalía o uso simultáneo)
            {
                "id": "R4",
                "exceso": "Medio",
                "amplitud": "Estrecha",
                "consequent": 45.0,
                "justification": "Exceso moderado confirmado con alta precisión en la banda. Requiere atención moderada."
            },
            {
                "id": "R5",
                "exceso": "Medio",
                "amplitud": "Media",
                "consequent": 55.0,
                "justification": "Exceso moderado y variabilidad habitual. Prioridad media de verificación."
            },
            {
                "id": "R6",
                "exceso": "Medio",
                "amplitud": "Amplia",
                "consequent": 70.0,
                "justification": "Exceso moderado pero con riesgo de picos elevados debido a la gran amplitud. Prioridad media-alta."
            },
            # Exceso Alto (Consumo severamente por encima de la referencia habitual)
            {
                "id": "R7",
                "exceso": "Alto",
                "amplitud": "Estrecha",
                "consequent": 85.0,
                "justification": "Exceso significativo de consumo certero y definido. Alta prioridad de intervención."
            },
            {
                "id": "R8",
                "exceso": "Alto",
                "amplitud": "Media",
                "consequent": 90.0,
                "justification": "Exceso severo esperado con incertidumbre estándar. Alta prioridad de ahorro."
            },
            {
                "id": "R9",
                "exceso": "Alto",
                "amplitud": "Amplia",
                "consequent": 100.0,
                "justification": "Exceso crítico con riesgo extremo en la cota superior P90. Máxima prioridad inmediata."
            },
        ]

    def fuzzify_exceso(self, exceso: float) -> Dict[str, float]:
        """
        Funciones de pertenencia para Exceso (%):
        - Bajo: Trapezoidal [0, 0, 20, 40]
        - Medio: Triangular [20, 50, 80]
        - Alto: Trapezoidal con soporte extendido [60, 80, 200, 200]
        """
        exceso_clipped = max(0.0, float(exceso))
        
        # Bajo
        mu_bajo = trapmf(exceso_clipped, -1.0, 0.0, 20.0, 40.0)
        
        # Medio
        mu_medio = trimf(exceso_clipped, 20.0, 50.0, 80.0)
        
        # Alto
        mu_alto = trapmf(exceso_clipped, 60.0, 80.0, 1000.0, 1000.0)
        
        return {
            "Bajo": round(mu_bajo, 4),
            "Medio": round(mu_medio, 4),
            "Alto": round(mu_alto, 4)
        }

    def fuzzify_amplitud(self, amplitud: float) -> Dict[str, float]:
        """
        Funciones de pertenencia para Amplitud Relativa (%):
        - Estrecha: Trapezoidal [0, 0, 30, 50]
        - Media: Triangular [30, 60, 90]
        - Amplia: Trapezoidal con soporte extendido [70, 90, 1000, 1000]
        """
        amplitud_clipped = max(0.0, float(amplitud))
        
        # Estrecha
        mu_estrecha = trapmf(amplitud_clipped, -1.0, 0.0, 30.0, 50.0)
        
        # Media
        mu_media = trimf(amplitud_clipped, 30.0, 60.0, 90.0)
        
        # Amplia
        mu_amplia = trapmf(amplitud_clipped, 70.0, 90.0, 1000.0, 1000.0)
        
        return {
            "Estrecha": round(mu_estrecha, 4),
            "Media": round(mu_media, 4),
            "Amplia": round(mu_amplia, 4)
        }

    @staticmethod
    def classify_priority(score: float) -> str:
        """
        Escala cualitativa de interpretación de prioridad [0 - 100]:
        - Baja: [0, 35]
        - Media: (35, 70]
        - Alta: (70, 100]
        """
        if score <= 35.0:
            return "Baja"
        elif score <= 70.0:
            return "Media"
        else:
            return "Alta"

    def evaluate(self, exceso: float, amplitud: float) -> Dict[str, Any]:
        """
        Evalúa el sistema Sugeno orden cero mediante T-norma mínimo y promedio ponderado.
        """
        mu_e = self.fuzzify_exceso(exceso)
        mu_a = self.fuzzify_amplitud(amplitud)

        active_rules = []
        numerator = 0.0
        denominator = 0.0

        for rule in self.rules:
            # Fuerza de activación: T-norma mínimo
            w = min(mu_e[rule["exceso"]], mu_a[rule["amplitud"]])
            if w > 0.0:
                active_rules.append({
                    "id": rule["id"],
                    "exceso_term": rule["exceso"],
                    "amplitud_term": rule["amplitud"],
                    "mu_exceso": mu_e[rule["exceso"]],
                    "mu_amplitud": mu_a[rule["amplitud"]],
                    "strength_w": round(w, 4),
                    "consequent_z": rule["consequent"],
                    "product": round(w * rule["consequent"], 4),
                    "justification": rule["justification"]
                })
                numerator += w * rule["consequent"]
                denominator += w

        if denominator > 0.0:
            priority_score = numerator / denominator
        else:
            # Fallback seguro en extremos si ninguna regla activara (por diseño siempre activa)
            priority_score = 50.0

        priority_score = round(priority_score, 2)
        category = self.classify_priority(priority_score)

        return {
            "inputs": {
                "exceso_pct": round(exceso, 2),
                "amplitud_pct": round(amplitud, 2)
            },
            "membership_degrees": {
                "exceso": mu_e,
                "amplitud": mu_a
            },
            "active_rules": active_rules,
            "numerator_sum_w_z": round(numerator, 4),
            "denominator_sum_w": round(denominator, 4),
            "priority_score": priority_score,
            "priority_category": category
        }
