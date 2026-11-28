# Diagnóstico del Consumo Eléctrico con Lógica Difusa
**Tecnológico Nacional de México · Campus Culiacán**  
**Materia:** Inteligencia Artificial  

Este proyecto implementa una solución de diagnóstico predictivo y prescriptivo del consumo eléctrico residencial utilizando:
1. **Modelo Preentrenado de Series Temporales:** `Chronos-Bolt Tiny` de Amazon (`amazon/chronos-bolt-tiny` en Hugging Face), evaluando lecturas en intervalos de 10 minutos para obtener los cuantiles probabilísticos P10, P50 y P90.
2. **Sistema de Inferencia Difusa tipo Sugeno (Orden Cero):** Determina la prioridad de revisión (escala 0 a 100: Baja, Media, Alta) combinando el *Exceso de Consumo (%)* y la *Amplitud Relativa de la Banda Predictiva (%)*.
3. **Motor de Recomendaciones de Ahorro Energético CFE:** Basado en publicaciones institucionales de la Comisión Federal de Electricidad (*Somos más que ahorro* y *¡Y se hizo la luz!*), incorporando activación gradual y gestión de hechos desconocidos.

---

## Estructura del Repositorio

```
ProyectoIA/
│
├── assets/                          # Gráficos generados en alta resolución (funciones, superficie 3D, comparativas)
├── data/                            # Dataset Appliances Energy Prediction (UCI / Hugging Face)
│   └── energydata_complete.csv
├── src/                             # Código fuente modular
│   ├── __init__.py
│   ├── data_loader.py               # Carga, validación de 144 pasos temporales y cálculo de mediana histórica
│   ├── forecaster.py                # Pipeline y wrapper de Chronos-Bolt Tiny
│   ├── fuzzy_sugeno.py              # Funciones de pertenencia, 9 reglas Sugeno y promedio ponderado
│   ├── cfe_rules.py                 # Motor de reglas CFE, activación gradual y manejo de datos faltantes
│   └── pipeline.py                  # Orquestador del diagnóstico integral
├── tests/
│   ├── test_historical.py           # Pruebas históricas H1, H2 y H3
│   └── test_controlled.py           # Pruebas controladas C1 a C5 y caso de traslape manual
├── app.py                           # Aplicación de consola interactiva con menú
├── generate_report_assets.py        # Generación de curvas y superficies
├── requirements.txt                 # Dependencias del entorno
├── REPORTE_PROYECTO.md              # Reporte técnico completo con tablas y evidencia
└── README.md
```

---

## Instrucciones para Ejecución Local

### 1. Clonar el repositorio y acceder a la carpeta del proyecto
```bash
git clone https://github.com/Luxaroth963/ProyectoIA.git
cd ProyectoIA/ProyectoIA
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Descargar datos y preparar el modelo
```bash
python download_and_prep.py
```

### 4. Ejecutar las Pruebas Controladas (C1 - C5 y traslape manual)
```bash
python tests/test_controlled.py
```

### 5. Ejecutar las Pruebas Históricas (H1 - H3 con Chronos-Bolt Tiny)
```bash
python tests/test_historical.py
```

### 6. Ejecutar la Aplicación Interactiva
```bash
python app.py
```

---

## Enlaces a Recursos y Modelos
- **Modelo Chronos-Bolt Tiny:** [amazon/chronos-bolt-tiny en Hugging Face](https://huggingface.co/amazon/chronos-bolt-tiny)
- **Dataset Smart Home Energy Prediction:** [UCI Appliances Energy Prediction Repository](https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction)
- **Publicaciones CFE:** 
  - *Somos más que ahorro. Guía de consumo responsable* (CFE - Algarabía)
  - *¡Y se hizo la luz! 18 preguntas para aprender sobre energía eléctrica* (CFE)
