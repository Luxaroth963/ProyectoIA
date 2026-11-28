# Reporte Técnico: Diagnóstico del Consumo Eléctrico con Lógica Difusa
**Institución:** Tecnológico Nacional de México · Campus Culiacán  
**Materia:** Inteligencia Artificial  
**Modelo de Pronóstico:** Chronos-Bolt Tiny (`amazon/chronos-bolt-tiny` en Hugging Face)  
**Sistema de Inferencia Difusa:** Tipo Sugeno de Orden Cero  
**Fundamentación de Recomendaciones:** Publicaciones Oficiales de la Comisión Federal de Electricidad (CFE)

---

## 1. Diseño del Sistema

### 1.1. Arquitectura General de la Solución
El sistema integra modelos de aprendizaje profundo para series de tiempo y razonamiento aproximado mediante lógica difusa en una arquitectura por etapas:
1. **Carga y Validación de Datos:** Se extrae una ventana móvil de **144 lecturas consecutivas** (equivalentes a 24 horas continuas a intervalos de 10 minutos) de la variable `Appliances` en el dataset *Smart Home Appliance Energy Prediction*.
2. **Cálculo del Consumo Habitual (Referencia):** Se calcula la mediana de las lecturas registradas exactamente en la misma franja de 10 minutos durante los **14 días anteriores** al corte.
3. **Pronóstico Probabilístico:** El modelo preentrenado **Chronos-Bolt Tiny** procesa las 144 lecturas y genera los cuantiles P10 (límite inferior), P50 (pronóstico central) y P90 (límite superior) para el intervalo siguiente.
4. **Cálculo de Variables de Entrada de Sugeno:**
   $$\text{Exceso (\%)} = \max\left(0, \frac{\text{P50} - \text{referencia}}{\text{referencia}} \times 100\right)$$
   $$\text{Amplitud Relativa (\%)} = \frac{\text{P90} - \text{P10}}{\text{referencia}} \times 100$$
5. **Inferencia Difusa Sugeno (Orden Cero):** Determina la **Prioridad de Verificación** $[0, 100]$ (Baja, Media, Alta) evaluando el exceso y la dispersión predictiva.
6. **Motor Prescriptivo CFE:** Evalúa hechos reportados por el usuario respecto a electrodomésticos clave (aire acondicionado, aparatos en standby, refrigerador e iluminación) para emitir acciones de ahorro fundamentadas o solicitar aclaraciones ante datos desconocidos.

```
                    ┌───────────────────────────┐
                    │  144 Lecturas Históricas  │
                    │   (Intervalos de 10 min)  │
                    └─────────────┬─────────────┘
                                  ▼
                   ┌─────────────────────────────┐
                   │ Chronos-Bolt Tiny (Amazon)  │
                   │      P10, P50, P90          │
                   └──────────────┬──────────────┘
                                  │
         ┌────────────────────────┴────────────────────────┐
         ▼                                                 ▼
┌──────────────────┐                              ┌──────────────────┐
│    Exceso (%)    │                              │   Amplitud (%)   │
└────────┬─────────┘                              └────────┬─────────┘
         │                                                 │
         └────────────────────────┬────────────────────────┘
                                  ▼
                ┌───────────────────────────────────┐
                │   Sistema Sugeno de Orden Cero    │
                │     9 Reglas (T-norma Mínimo)     │
                └─────────────────┬─────────────────┘
                                  ▼
                ┌───────────────────────────────────┐
                │ Prioridad de Verificación [0-100] │
                │        (Baja, Media, Alta)        │
                └─────────────────┬─────────────────┘
                                  │
         ┌────────────────────────┴────────────────────────┐
         │                                                 │
         ▼                                                 ▼
┌────────────────────────────────┐       ┌────────────────────────────────┐
│   Hechos sobre Aparatos        │       │   Recomendaciones Oficiales    │
│ (Estado, Temp, Standby, etc.)  │ ----> │    Comisión Federal de         │
│                                │       │    Electricidad (CFE)          │
└────────────────────────────────┘       └────────────────────────────────┘
```

---

### 1.2. Funciones de Pertenencia y Justificación

Se definieron tres términos lingüísticos para cada variable de entrada:
- **Exceso (%):** `Bajo`, `Medio`, `Alto`.
- **Amplitud Relativa (%):** `Estrecha`, `Media`, `Amplia`.

#### Justificación de Puntos de Corte y Traslape
1. **Exceso de Consumo:**
   - **Bajo:** Trapezoidal $[-1, 0, 20, 40]$. Si el exceso es inferior al 20%, se considera consumo plenamente normal (pertenencia 1.0). Entre 20% y 40% comienza a solaparse con Medio.
   - **Medio:** Triangular $[20, 50, 80]$. Tiene su cúspide ideal en el 50% de incremento sobre el habitual (pertenencia 1.0 en C2). Traslapa con Bajo de 20% a 40% y con Alto de 60% a 80%.
   - **Alto:** Trapezoidal $[60, 80, 1000, 1000]$. A partir del 80% de sobreconsumo la gravedad es máxima (pertenencia 1.0 en C3).
   - **Cobertura completa:** Toda entrada válida activa al menos una función; en los puntos de corte la suma de pertenencias es $\sum \mu = 1.0$.

2. **Amplitud Relativa de Banda:**
   - **Estrecha:** Trapezoidal $[-1, 0, 30, 50]$. Incertidumbre baja y pronóstico muy certero ($\le 30\%$).
   - **Media:** Triangular $[30, 60, 90]$. Dispersión moderada habitual en cargas estocásticas de electrodomésticos (pertenencia 1.0 en 60%, casos C1 y C2).
   - **Amplia:** Trapezoidal $[70, 90, 1000, 1000]$. Alta incertidumbre o posibilidad de sobrepicos severos ($\ge 90\%$, perteneciente 1.0 en 100%, caso C3).

#### Gráficas de las Funciones de Pertenencia
- **Exceso (%):** `assets/mf_exceso.png`
- **Amplitud (%):** `assets/mf_amplitud.png`

---

### 1.3. Matriz de Sugeno de Orden Cero

El sistema implementa 9 reglas con salidas constantes $z_i \in [0, 100]$:

| Regla | Antecedente: Exceso | Antecedente: Amplitud | Salida Constante ($z_i$) | Interpretación Cualitativa | Justificación del Criterio |
|:---:|:---:|:---:|:---:|:---:|:---|
| **R1** | Bajo | Estrecha | **10.0** | Prioridad Mínima | Consumo normal proyectado con alta certeza. No amerita intervención. |
| **R2** | Bajo | Media | **20.0** | Prioridad Baja | Consumo normal dentro de la variabilidad cotidiana esperada. |
| **R3** | Bajo | Amplia | **35.0** | Prioridad Baja-Media | Consumo habitual pero cota superior P90 elevada; vigilancia preventiva. |
| **R4** | Medio | Estrecha | **45.0** | Prioridad Media | Exceso moderado confirmado con precisión. Amerita revisión de hábitos. |
| **R5** | Medio | Media | **55.0** | Prioridad Media | Exceso típico de aparatos en uso concurrente. Requiere verificación estándar. |
| **R6** | Medio | Amplia | **70.0** | Prioridad Media-Alta | Exceso moderado con riesgo de saltos bruscos hacia P90. Atención prioritaria. |
| **R7** | Alto | Estrecha | **85.0** | Prioridad Alta | Anomalía severa confirmada certeramente. Intervención correctiva inmediata. |
| **R8** | Alto | Media | **90.0** | Prioridad Alta | Gran sobreconsumo altamente probable. Medidas inmediatas de desconexión. |
| **R9** | Alto | Amplia | **100.0** | Prioridad Máxima | Consumo crítico con potencial de picos energéticos muy elevados. Alarma máxima. |

#### Comportamiento Monótono del Sistema:
- **Al aumentar el Exceso:** La prioridad se incrementa enérgicamente (desplazamiento vertical en la matriz), ya que la magnitud de la energía consumida por encima del consumo habitual es el indicador directo de sobrecosto en la factura.
- **Al ensancharse la Banda:** La prioridad crece de manera incremental (desplazamiento horizontal), incorporando el principio de precaución: ante mayor incertidumbre en el pico superior P90, el sistema asigna mayor urgencia de inspección.

#### Escala de Interpretación de Prioridad:
- **Baja:** $[0, 35]$
- **Media:** $(35, 70]$
- **Alta:** $(70, 100]$

#### Superficie de Control 3D:
- Visualizada en `assets/superficie_sugeno_3d.png`.

---

### 1.4. Registro de Reglas de Recomendación CFE

Las recomendaciones fueron fundamentadas en:
1. *Somos más que ahorro. Guía de consumo responsable* (Comisión Federal de Electricidad).
2. *¡Y se hizo la luz! 18 preguntas para aprender sobre energía eléctrica* (CFE, pp. 110-111).

| ID Regla | Equipo / Hábito | Fuente CFE | Entradas Requeridas | Antecedente Lógico | Acción Recomendada | Umbrales CFE vs Equipo |
|:---|:---|:---|:---|:---|:---|:---|
| **CFE-REC-01** | Aire Acondicionado | *Somos más que ahorro* (Climatización) / *¡Y se hizo la luz!* (p. 110) | `ac_on`, `ac_temp` | `ac_on == True` y `ac_temp < 25°C` | Ajustar termostato a 25 °C, cerrar puertas/ventanas y limpiar filtros semanalmente. | **CFE:** 25 °C óptimo; cada grado menos eleva 4-6% el consumo.<br>**Equipo:** Función gradual $\mu_{\text{gradual}}(T) = \min(1, \max(0.1, \frac{25-T}{7}))$. |
| **CFE-REC-02** | Consumo Fantasma (Standby) | *Somos más que ahorro* (Electrónicos) / *¡Y se hizo la luz!* (p. 111) | `standby_devices_present` | `standby_devices_present == True` | Desconectar pantallas, consolas, microondas y cargadores o usar multicontacto con interruptor. | **CFE:** Equipos en reposo consumen hasta 10% del recibo residencial.<br>**Equipo:** Activación booleana ante presencia de cargas inactivas. |
| **CFE-REC-03** | Refrigerador | *¡Y se hizo la luz!* (p. 110) / *Somos más que ahorro* | `fridge_near_heat_or_wall` | `fridge_near_heat_or_wall == True` | Separar mínimo 10 cm del muro, alejar de estufa o sol directo y limpiar empaques. | **CFE:** 10 cm libres para ventilación; cada grado de frío extra consume ~5% más.<br>**Equipo:** Activación booleana si incumple distancia o aislamiento. |
| **CFE-REC-04** | Iluminación Eficiente | *Somos más que ahorro* (Iluminación) / *¡Y se hizo la luz!* (p. 110) | `lights_in_empty_rooms`, `has_incandescent_bulbs` | `lights_in_empty_rooms == True` ó `has_incandescent_bulbs == True` | Apagar luces en estancias desocupadas y reemplazar bombillas por tecnología LED. | **CFE:** Lámparas LED ahorran $>80\%$ y duran $>10,000$ hrs.<br>**Equipo:** Disparo si hay focos encendidos sin ocupación o uso de incandescentes. |

#### Manejo de Respuestas Desconocidas
Si un dato del usuario es `None` o desconocido:
- La regla **no se descarta silenciosamente ni asume valores falsos**.
- Se coloca en la lista de `pending_confirmations`, notificando claramente al usuario la pregunta específica que debe confirmar para validar la recomendación.
- La prioridad numérica de revisión difusa (que depende de P10, P50, P90 y referencia) **no se ve afectada**, garantizando robustez analítica.

#### Criterio de Ordenamiento de Recomendaciones
Cuando múltiples recomendaciones son aplicables, se ordenan jerárquicamente por:
1. **Impacto energético estimado según CFE:** 
   - 1° Climatización / Aire acondicionado (aparato de mayor consumo en verano).
   - 2° Refrigerador (equipo de operación ininterrumpida las 24 horas).
   - 3° Consumo fantasma en electrónicos (carga acumulativa pasiva).
   - 4° Iluminación.
2. **Grado de severidad de activación gradual:** Priorizando anomalías con mayor desviación térmica en el termostato.

---

## 2. Pruebas Históricas H1 – H3

Se procesaron los tres cortes exigidos en la partición de datos reales, verificando la continuidad de 144 lecturas (24 horas previas) y la disponibilidad de lecturas en la misma franja en los 14 días anteriores.

### 2.1. Tabla de Resultados de Pronóstico y Diagnóstico Histórico

| Caso | Nombre | Fecha y Hora de Corte | Hora Objetivo a Pronosticar | P10 (Wh) | P50 (Wh) | P90 (Wh) | Referencia Habitual (Wh) | Lectura Real (Wh) | Exceso (%) | Amplitud Relativa (%) | Prioridad Obtenida | Categoría | Reglas Activadas | Error Chronos \|P50 - Real\| (Wh) | Última Lectura Naive (Wh) | Error Naive \|Última - Real\| (Wh) |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **H1** | Mañana | 15/02/2016 06:50 | 15/02/2016 07:00 | 25.48 | 37.65 | 52.72 | 50.0 | 70.0 | 0.00 % | 54.48 % | **20.0** | Baja | R2 (w=0.82) | **32.35** | 30.0 | **40.00** |
| **H2** | Mediodía | 15/03/2016 13:50 | 15/03/2016 14:00 | 40.63 | 53.59 | 106.19 | 70.0 | 50.0 | 0.00 % | 93.66 % | **35.0** | Baja | R3 (w=1.00) | **3.59** | 50.0 | **0.00** |
| **H3** | Tarde | 15/04/2016 18:40 | 15/04/2016 18:50 | 59.67 | 111.31 | 258.99 | 125.0 | 100.0 | 0.00 % | 159.46 % | **35.0** | Baja | R3 (w=1.00) | **11.31** | 100.0 | **0.00** |

### 2.2. Análisis Comparativo: Chronos-Bolt Tiny vs Naive Baseline
- En **H1 (Mañana)**, el modelo preentrenado Chronos-Bolt Tiny logró un error absoluto de **32.35 Wh**, superando al pronóstico persistente Naive (**40.00 Wh**). Chronos anticipó la tendencia de reactivación matutina de cargas desde las 30 Wh basales.
- En **H2 y H3**, la última lectura observada coincidió casualmente de manera exacta con el valor del intervalo siguiente, resultando en un error Naive nulo (0.0 Wh). Sin embargo, Chronos-Bolt entregó un pronóstico central P50 sumamente cercano (error de solo 3.59 Wh en H2 y 11.31 Wh en H3) y, crucialmente, **generó la banda predictiva P10-P90**. 
- Esta banda predictiva es indispensable para cuantificar la incertidumbre: en H3 la amplitud alcanzó 159.46%, lo que alertó preventivamente al sistema difuso (activando R3 y elevando la prioridad de 20 a 35), capacidad que un pronóstico puntual o ingenuo no puede brindar.

---

## 3. Pruebas Controladas C1 – C5

Se evaluaron los 5 casos de control directamente en el sistema difuso y en el motor de recomendaciones:

| Caso | Nombre | P10 / P50 / P90 (Wh) | Referencia (Wh) | Exceso (%) | Amplitud (%) | Prioridad Esperada | Prioridad Obtenida | Categoría | Recomendaciones CFE Activadas / Estado |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **C1** | Consumo habitual | 56 / 80 / 104 | 80 | 0.0 % | 60.0 % | 20.0 | **20.0** | Baja | Consumo normal, no se activan alertas innecesarias. |
| **C2** | Exceso conocido | 96 / 120 / 144 | 80 | 50.0 % | 60.0 % | 55.0 | **55.0** | Media | CFE-REC-01 (Aire Acondicionado a 21 °C, severidad 57.1%) y CFE-REC-02 (Standby). |
| **C3** | Exceso y banda amplia | 96 / 144 / 176 | 80 | 80.0 % | 100.0 % | 100.0 | **100.0** | Alta | Máxima prioridad activada por Regla R9. |
| **C4** | Dato desconocido | 96 / 120 / 144 | 80 | 50.0 % | 60.0 % | 55.0 | **55.0** | Media | Se retira la temperatura del AA. CFE-REC-01 pasa a **Confirmación Pendiente**. |
| **C5** | Sin referencia | 96 / 120 / 144 | Sin dato | N/A | N/A | Sin calcular | **Sin calcular** | N/A | Muestra pronóstico P10/P50/P90 e indica imposibilidad de calcular prioridad difusa. |

### 3.1. Explicación de la Diferencia entre C2 y C4
- **Comportamiento Numérico:** En ambos casos, las entradas energéticas P10, P50, P90 y la Referencia son idénticas (120 Wh vs 80 Wh, generando 50% de exceso y 60% de amplitud). Por lo tanto, la **prioridad difusa es exactamente 55.0 (Media)** en C2 y C4.
- **Comportamiento Prescriptivo:** 
  - En **C2**, el usuario declaró hechos precisos (`ac_on=True`, `ac_temp=21°C`). El motor activó CFE-REC-01 con un grado gradual de 0.57, calculando un +20% de consumo atribuible al termostato y recomendando subirlo a 25 °C.
  - En **C4**, al marcar la temperatura como **desconocida**, el sistema evita emitir una recomendación infundada y genera una solicitud de confirmación: *"Por favor confirme si el aire acondicionado está encendido y a qué temperatura (°C) está regulado el termostato"*.

### 3.2. Tratamiento del Caso C5 (Sin Referencia)
- Cuando la referencia habitual no está disponible (o vale 0), el cálculo de $Exceso$ y $Amplitud$ implicaría una división entre cero o una comparación sin base.
- El sistema informa de forma transparente el pronóstico obtenido (P10=96, P50=120, P90=144 Wh) pero declara la **prioridad como "Sin calcular"**. Si el usuario provee hechos de aparatos, estos se evalúan de forma independiente.

---

## 4. Comprobación Manual en el Traslape de Funciones

Para demostrar el funcionamiento matemático del motor Sugeno sin ambigüedades, se seleccionó un punto de prueba en el traslape de funciones:
$$\text{Exceso } (E) = 30.0\%, \quad \text{Amplitud } (A) = 40.0\%$$

### Paso 1: Fuzzificación de Entradas
1. **Exceso ($E = 30.0\%$):**
   - $\mu_{\text{Bajo}}(30) = \frac{40 - 30}{40 - 20} = \frac{10}{20} = \mathbf{0.5000}$
   - $\mu_{\text{Medio}}(30) = \frac{30 - 20}{50 - 20} = \frac{10}{30} = \mathbf{0.3333}$
   - $\mu_{\text{Alto}}(30) = \mathbf{0.0000}$
2. **Amplitud ($A = 40.0\%$):**
   - $\mu_{\text{Estrecha}}(40) = \frac{50 - 40}{50 - 30} = \frac{10}{20} = \mathbf{0.5000}$
   - $\mu_{\text{Media}}(40) = \frac{40 - 30}{60 - 30} = \frac{10}{30} = \mathbf{0.3333}$
   - $\mu_{\text{Amplia}}(40) = \mathbf{0.0000}$

### Paso 2: Evaluación de Fuerzas de Activación (T-norma Mínimo)
Se activan exactamente cuatro reglas:
- **R1 (Bajo, Estrecha, $z_1 = 10.0$):**  
  $$w_1 = \min(\mu_{\text{Bajo}}, \mu_{\text{Estrecha}}) = \min(0.5000, 0.5000) = \mathbf{0.5000}$$
  $$w_1 \cdot z_1 = 0.5000 \times 10.0 = \mathbf{5.0000}$$

- **R2 (Bajo, Media, $z_2 = 20.0$):**  
  $$w_2 = \min(\mu_{\text{Bajo}}, \mu_{\text{Media}}) = \min(0.5000, 0.3333) = \mathbf{0.3333}$$
  $$w_2 \cdot z_2 = 0.3333 \times 20.0 = \mathbf{6.6667}$$

- **R4 (Medio, Estrecha, $z_4 = 45.0$):**  
  $$w_4 = \min(\mu_{\text{Medio}}, \mu_{\text{Estrecha}}) = \min(0.3333, 0.5000) = \mathbf{0.3333}$$
  $$w_4 \cdot z_4 = 0.3333 \times 45.0 = \mathbf{15.0000}$$

- **R5 (Medio, Media, $z_5 = 55.0$):**  
  $$w_5 = \min(\mu_{\text{Medio}}, \mu_{\text{Media}}) = \min(0.3333, 0.3333) = \mathbf{0.3333}$$
  $$w_5 \cdot z_5 = 0.3333 \times 55.0 = \mathbf{18.3333}$$

### Paso 3: Defuzzificación por Promedio Ponderado
- **Suma de fuerzas ponderadas (Denominador):**
  $$\sum w_i = w_1 + w_2 + w_4 + w_5 = 0.5000 + 0.3333 + 0.3333 + 0.3333 = \mathbf{1.5000}$$
- **Suma de productos (Numerador):**
  $$\sum w_i z_i = 5.0000 + 6.6667 + 15.0000 + 18.3333 = \mathbf{45.0000}$$
- **Salida Final:**
  $$Z = \frac{\sum w_i z_i}{\sum w_i} = \frac{45.0000}{1.5000} = \mathbf{30.00}$$

**Conclusión del cálculo manual:** La prioridad resultante es **30.00**, clasificada como **Baja** ($\le 35$). El cálculo manual coincide al 100% con la salida programática del sistema.

---

## 5. Conclusiones y Discusión Técnica

### 5.1. Qué Funcionó Exitosamente
1. **Capacidad Probabilística de Chronos-Bolt Tiny:** El modelo preentrenado en arquitecturas tipo Transformer demostró una notable capacidad zero-shot para capturar la periodicidad circadiana del consumo eléctrico sin necesidad de reentrenamiento.
2. **Robustez del Sistema Sugeno:** La formulación de Sugeno de orden cero permitió una transición suave y continua entre niveles de prioridad, evitando los saltos bruscos típicos de umbrales rígidos.
3. **Integración de Recomendaciones CFE:** El diseño de activación gradual y la gestión de hechos desconocidos aportan un valor práctico directo para el usuario residencial.

### 5.2. En Qué Casos Hubo Diferencias y Limitaciones
- En los cortes históricos de mediodía y tarde (H2 y H3), la lectura previa puntual coincidió exactamente con el intervalo siguiente debido a hábitos estables en ese hogar específico, haciendo que el error absoluto del Naive fuera nulo. No obstante, Chronos aportó información prospectiva esencial a través de sus cuantiles P10 y P90, permitiendo estimar el riesgo de pico.

### 5.3. Requisitos para Atribuir Consumo a un Aparato Específico
El conjunto de datos analizado registra únicamente el **consumo eléctrico agregado** del hogar. Para atribuir fehacientemente una porción del exceso a un electrodoméstico individual se requiere:
1. **Medición Desagregada (Submetering):** Enchufes inteligentes o medidores individuales por circuito (CT clamps en el centro de carga).
2. **Monitoreo No Intrusivo de Carga (NILM):** Técnicas basadas en alta frecuencia de muestreo (kHz o MHz) para identificar firmas eléctricas características (armónicos, factor de potencia y transitorios de arranque de compresores o motores).
3. **Telemetría de Estado y Sensores Ambientales:** Registro continuo del estado del termostato, sensor de apertura de puertas del refrigerador y detectores de presencia en habitaciones.
