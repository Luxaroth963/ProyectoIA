"""
Módulo de Pronóstico con Chronos-Bolt Tiny.
Diagnóstico del consumo eléctrico - Inteligencia Artificial (TecNM Campus Culiacán).
"""

import torch
import numpy as np
from typing import Dict, Any, List, Union
from chronos import BaseChronosPipeline


class ChronosBoltForecaster:
    """
    Wrapper para el modelo preentrenado Chronos-Bolt Tiny ('amazon/chronos-bolt-tiny').
    Genera cuantiles P10, P50 y P90 para el siguiente intervalo de 10 minutos (prediction_length = 1).
    """

    def __init__(self, model_name: str = "amazon/chronos-bolt-tiny", device: str = None):
        self.model_name = model_name
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
            
        print(f"Cargando Chronos-Bolt Tiny en {self.device}...")
        self.pipeline = BaseChronosPipeline.from_pretrained(
            self.model_name,
            device_map=self.device,
            torch_dtype=torch.float32,
        )

    def forecast_quantiles(self, series_144: Union[np.ndarray, List[float]]) -> Dict[str, float]:
        """
        Dada una serie de 144 lecturas consecutivas de Appliances:
        Solicita P10, P50 y P90 para el siguiente intervalo de 10 minutos (1 paso).
        """
        # Convertir a tensor PyTorch float32
        context = torch.tensor(series_144, dtype=torch.float32)
        
        # Chronos predict_quantiles con [0.1, 0.5, 0.9]
        quantiles, _ = self.pipeline.predict_quantiles(
            inputs=context,
            prediction_length=1,
            quantile_levels=[0.1, 0.5, 0.9]
        )
        
        # quantiles shape: [batch_size, prediction_length, num_quantiles] o [prediction_length, num_quantiles]
        q_np = quantiles.detach().cpu().numpy()
        if q_np.ndim == 3:
            q_values = q_np[0, 0, :]
        elif q_np.ndim == 2:
            q_values = q_np[0, :]
        else:
            q_values = q_np.flatten()

        p10 = float(q_values[0])
        p50 = float(q_values[1])
        p90 = float(q_values[2])

        return {
            "P10": round(p10, 2),
            "P50": round(p50, 2),
            "P90": round(p90, 2)
        }
