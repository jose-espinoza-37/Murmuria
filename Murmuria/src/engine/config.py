"""Lectura de config.json y de los archivos de data/. (Sin pygame, sin red.)"""
from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RUTA_CONFIG = RAIZ / "config.json"
DIR_DATA = RAIZ / "data"


def cargar_config(ruta=None) -> dict:
    ruta = Path(ruta) if ruta else RUTA_CONFIG
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_datos(nombre: str):
    """Carga un JSON de la carpeta data/ (ej. 'nodos.json' o 'textos/finales.json')."""
    with open(DIR_DATA / nombre, encoding="utf-8") as f:
        return json.load(f)
