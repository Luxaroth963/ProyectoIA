"""
Script para descargar el dataset y descargar/verificar el modelo Chronos-Bolt Tiny.
"""

import os
import urllib.request
import pandas as pd
import torch
from chronos import BaseChronosPipeline

DATA_DIR = "data"
CSV_PATH = os.path.join(DATA_DIR, "energydata_complete.csv")
UCI_URL = "https://raw.githubusercontent.com/LuisM78/Appliances-energy-prediction-data/master/energydata_complete.csv"

def prepare_data():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CSV_PATH):
        print(f"Descargando dataset desde {UCI_URL} ...")
        urllib.request.urlretrieve(UCI_URL, CSV_PATH)
        print("Dataset descargado exitosamente.")
    else:
        print(f"Dataset ya existe en {CSV_PATH}.")
        
    df = pd.read_csv(CSV_PATH)
    print(f"Dimensiones del dataset: {df.shape}")
    print(f"Columnas principales: {list(df.columns[:5])}")
    print(f"Rango de fechas: {df['date'].min()} a {df['date'].max()}")

def prepare_model():
    print("Cargando modelo Chronos-Bolt Tiny ('amazon/chronos-bolt-tiny')...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Dispositivo seleccionado: {device}")
    pipeline = BaseChronosPipeline.from_pretrained(
        "amazon/chronos-bolt-tiny",
        device_map=device,
        torch_dtype=torch.float32,
    )
    print("Modelo Chronos-Bolt Tiny inicializado y listo.")
    return pipeline

if __name__ == "__main__":
    prepare_data()
    prepare_model()
