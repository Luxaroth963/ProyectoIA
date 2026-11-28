"""
Módulo de Recomendaciones de Ahorro respaldadas por CFE.
Diagnóstico del consumo eléctrico - Inteligencia Artificial (TecNM Campus Culiacán).
"""

from typing import Dict, List, Any, Optional


class CFERecommendationEngine:
    """
    Motor de recomendaciones basado en las publicaciones oficiales de CFE:
    1. 'Somos más que ahorro. Guía de consumo responsable' (CFE - Editorial Algarabía)
    2. '¡Y se hizo la luz! 18 preguntas para aprender sobre energía eléctrica' (CFE, págs. 110-111)
    """

    def __init__(self):
        self.rules_registry = [
            {
                "id": "CFE-REC-01",
                "appliance_habit": "Aire Acondicionado (Temperatura y Confort)",
                "source": "Somos más que ahorro (Sección Climatización y AA) / ¡Y se hizo la luz! (p. 110-111)",
                "required_inputs": ["ac_on", "ac_temp"],
                "cfe_thresholds": "25 °C es la temperatura óptima recomendada. Cada grado por debajo incrementa entre 4% y 6% el consumo de energía.",
                "team_thresholds": "Activación gradual modelada linealmente entre 18 °C y 25 °C para calcular la severidad del sobreconsumo.",
                "action": "Ajustar el termostato a 25 °C, mantener habitaciones cerradas y dar mantenimiento/limpieza semanal a los filtros.",
                "missing_prompt": "Por favor confirme si el aire acondicionado está encendido y a qué temperatura (°C) está regulado el termostato."
            },
            {
                "id": "CFE-REC-02",
                "appliance_habit": "Consumo Fantasma / Modo Standby (Electrónicos)",
                "source": "Somos más que ahorro (Sección Electrónicos) / ¡Y se hizo la luz! (p. 111)",
                "required_inputs": ["standby_devices_present"],
                "cfe_thresholds": "Equipos en modo de espera ('vampiros eléctricos') pueden representar hasta el 10% del recibo eléctrico.",
                "team_thresholds": "Regla booleana: se activa cuando hay equipos de ocio o cómputo enchufados sin uso activo.",
                "action": "Desconectar televisores, consolas de videojuegos, hornos de microondas y cargadores cuando no se utilicen, o emplear una regleta multicontacto con interruptor.",
                "missing_prompt": "Por favor confirme si tiene pantallas de TV, consolas de videojuegos o cargadores conectados en modo de espera (standby)."
            },
            {
                "id": "CFE-REC-03",
                "appliance_habit": "Refrigerador (Ventilación, Ubicación y Empaques)",
                "source": "¡Y se hizo la luz! (p. 110) / Somos más que ahorro",
                "required_inputs": ["fridge_near_heat_or_wall"],
                "cfe_thresholds": "Distancia mínima de 10 cm con respecto a la pared para ventilación del compresor; alejado de estufas o radiación solar directa. Cada grado más de frío extra consume ~5% más.",
                "team_thresholds": "Regla booleana que detecta mala ubicación física o empaques desgastados.",
                "action": "Separar el refrigerador al menos 10 cm del muro, ubicarlo lejos de la estufa/rayos solares y verificar que los empaques de las puertas sellen herméticamente.",
                "missing_prompt": "Por favor confirme si el refrigerador tiene al menos 10 cm de separación con la pared y si está alejado de estufas o calor directo."
            },
            {
                "id": "CFE-REC-04",
                "appliance_habit": "Iluminación Eficiente y Espacios Desocupados",
                "source": "Somos más que ahorro (Sección Iluminación) / ¡Y se hizo la luz! (p. 110)",
                "required_inputs": ["lights_in_empty_rooms", "has_incandescent_bulbs"],
                "cfe_thresholds": "Lámparas LED ahorran más del 80% de electricidad frente a bombillas incandescentes y duran más de 10,000 horas.",
                "team_thresholds": "Disparador si hay bombillas incandescentes o luces activadas en habitaciones vacías.",
                "action": "Apagar luminarias en estancias vacías y reemplazar bombillas convencionales o halógenas por tecnología LED de alta eficiencia.",
                "missing_prompt": "Por favor confirme si hay luces encendidas en habitaciones desocupadas o si utiliza focos incandescentes."
            }
        ]

    def evaluate_recommendations(self, user_facts: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evalúa las reglas de recomendación según los hechos proporcionados por el usuario.
        Maneja respuestas desconocidas y ordenamiento por impacto energético.
        """
        applicable_recommendations = []
        pending_confirmations = []

        # 1. Evaluar CFE-REC-01: Aire Acondicionado (Activación Gradual)
        ac_on = user_facts.get("ac_on")
        ac_temp = user_facts.get("ac_temp")

        if ac_on is None or (ac_on is True and ac_temp is None):
            pending_confirmations.append({
                "rule_id": "CFE-REC-01",
                "appliance": "Aire Acondicionado",
                "prompt": self.rules_registry[0]["missing_prompt"]
            })
        elif ac_on is True:
            # Activación gradual por desviación respecto a los 25 °C recomendados
            # Si T < 25°C, activación gradual: grado en [0, 1]
            if float(ac_temp) < 25.0:
                temp_diff = 25.0 - float(ac_temp)
                # Severidad normalizada: a 18°C o menos es 1.0 (máxima gravedad)
                gradual_degree = min(1.0, max(0.1, temp_diff / 7.0))
                # Estimación de sobreconsumo CFE: ~5% por cada grado debajo de 25°C
                estimated_excess_pct = round(temp_diff * 5.0, 1)
                
                applicable_recommendations.append({
                    "rule_id": "CFE-REC-01",
                    "priority_order": 1,
                    "title": "Ajuste de Climatización a 25 °C",
                    "source": self.rules_registry[0]["source"],
                    "gradual_activation_degree": round(gradual_degree, 2),
                    "details": (
                        f"El aire acondicionado está fijado a {ac_temp} °C ({round(temp_diff, 1)} °C por debajo del óptimo CFE de 25 °C). "
                        f"Esto genera un sobreconsumo aproximado de +{estimated_excess_pct}% en el compresor. "
                        f"Grado de severidad difusa: {round(gradual_degree * 100, 1)}%."
                    ),
                    "action": self.rules_registry[0]["action"],
                    "estimated_impact": "Alto"
                })

        # 2. Evaluar CFE-REC-02: Consumo Fantasma / Standby
        standby = user_facts.get("standby_devices_present")
        if standby is None:
            pending_confirmations.append({
                "rule_id": "CFE-REC-02",
                "appliance": "Aparatos Electrónicos en Standby",
                "prompt": self.rules_registry[1]["missing_prompt"]
            })
        elif standby is True:
            applicable_recommendations.append({
                "rule_id": "CFE-REC-02",
                "priority_order": 3,
                "title": "Eliminación de Cargas Fantasma (Modo de Espera)",
                "source": self.rules_registry[1]["source"],
                "gradual_activation_degree": 1.0,
                "details": "Aparatos electrónicos (pantallas, consolas, decodificadores) consumen energía en reposo. CFE estima que representan hasta el 10% del consumo residencial.",
                "action": self.rules_registry[1]["action"],
                "estimated_impact": "Medio"
            })

        # 3. Evaluar CFE-REC-03: Refrigerador
        fridge_issue = user_facts.get("fridge_near_heat_or_wall")
        if fridge_issue is None:
            pending_confirmations.append({
                "rule_id": "CFE-REC-03",
                "appliance": "Refrigerador",
                "prompt": self.rules_registry[2]["missing_prompt"]
            })
        elif fridge_issue is True:
            applicable_recommendations.append({
                "rule_id": "CFE-REC-03",
                "priority_order": 2,
                "title": "Optimización Térmica y Ventilación del Refrigerador",
                "source": self.rules_registry[2]["source"],
                "gradual_activation_degree": 1.0,
                "details": "El refrigerador requiere ventilación trasera adecuada (mínimo 10 cm) y aislamiento de fuentes de calor para evitar que el motor trabaje forzado constantemente.",
                "action": self.rules_registry[2]["action"],
                "estimated_impact": "Medio-Alto"
            })

        # 4. Evaluar CFE-REC-04: Iluminación
        lights_empty = user_facts.get("lights_in_empty_rooms")
        incandescent = user_facts.get("has_incandescent_bulbs")

        if lights_empty is None and incandescent is None:
            pending_confirmations.append({
                "rule_id": "CFE-REC-04",
                "appliance": "Iluminación",
                "prompt": self.rules_registry[3]["missing_prompt"]
            })
        elif lights_empty is True or incandescent is True:
            motives = []
            if lights_empty:
                motives.append("luces encendidas en estancias sin ocupación")
            if incandescent:
                motives.append("uso de focos incandescentes de alto consumo")
            applicable_recommendations.append({
                "rule_id": "CFE-REC-04",
                "priority_order": 4,
                "title": "Iluminación Eficiente y Apagado Oportuno",
                "source": self.rules_registry[3]["source"],
                "gradual_activation_degree": 1.0,
                "details": f"Se detectó: {', '.join(motives)}. Sustituir por LED reduce más del 80% del gasto en alumbrado según manuales CFE.",
                "action": self.rules_registry[3]["action"],
                "estimated_impact": "Medio"
            })

        # Criterio de ordenación: primero por prioridad de impacto energético intrínseco (priority_order)
        # y luego por el grado de activación si aplica
        applicable_recommendations.sort(key=lambda r: (r["priority_order"], -r["gradual_activation_degree"]))

        return {
            "applicable_recommendations": applicable_recommendations,
            "pending_confirmations": pending_confirmations,
            "total_applicable": len(applicable_recommendations),
            "total_pending": len(pending_confirmations)
        }
