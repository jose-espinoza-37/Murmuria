"""Final básico: se compara el estado interno (sin mecánica nueva)."""
from __future__ import annotations

from .config import cargar_datos
from .modelos import patrimonio


def calcular_final(estado, cfg) -> dict:
    """Gana quien más crece respecto a lo que tenía (patrimonio relativo)."""
    crec = {}
    for j, p0 in (("A", estado.patrimonio0_A), ("B", estado.patrimonio0_B)):
        crec[j] = (patrimonio(estado, cfg, j) - p0) / p0
    ganador = "B" if crec["B"] > crec["A"] else "A"
    textos = cargar_datos("textos/finales.json")
    return {
        "ganador": ganador,
        "crecimiento": {j: round(v, 3) for j, v in crec.items()},
        "patrimonio": {j: round(patrimonio(estado, cfg, j)) for j in ("A", "B")},
        "clientela_B": round(estado.clientela_B, 3),
        "dureza_B": estado.dureza_B,
        "lineas": textos[f"{ganador}_gana"],
    }
