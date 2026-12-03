"""Carga de config.json y de los datos JSON. Sin pygame, sin socket."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DATA = RAIZ / "data"


def cargar_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_config(ruta=None):
    return cargar_json(ruta or RAIZ / "config.json")


def cargar_datos(nombre):
    return cargar_json(DATA / nombre)
