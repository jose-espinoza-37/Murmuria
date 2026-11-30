"""Cartas como datos: carga, validación y vocabulario de efectos."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .config import cargar_datos

# Vocabulario de efectos: tipo -> claves obligatorias
EFECTOS_VALIDOS = {
    "sembrar": {"a", "fuerza"},
    "cambiar_dinero": {"delta"},
    "cambiar_stock": {"delta"},
    "cambiar_clientela": {"delta"},
    "cambiar_dureza": {"delta"},
    "cambiar_indicios": {"delta"},
    "cambiar_confianza_A": {"a", "delta"},
    "cambiar_confianza_B": {"a", "delta"},
    "cambiar_sospecha": {"a", "delta"},
    "cambiar_favor": {"a", "delta"},
    "reducir_creencia": {"a", "delta"},
}
TOKENS_OBJETIVO = {"@comerciantes", "@otros_comerciantes", "@masa", "@fijos", "@todos"}


@dataclass
class Carta:
    id: str
    jugador: str
    nombre: str
    texto: str
    categoria: str                  # A: mala|neutra   B: buena|media|sucia|traicion   pasiva
    riesgo: str = "ninguno"
    semana_min: int = 1
    mentira: Optional[str] = None   # None | "@auto" | id fijo
    efectos: list = field(default_factory=list)
    etiquetas: list = field(default_factory=list)
    tipo: str = "normal"            # normal | pasiva  (luego: especial | apuesta)


@dataclass
class CartaOfrecida:
    """Una carta concreta ofrecida en una ronda (con su mentira ya asignada)."""
    carta: Carta
    mentira_id: Optional[str] = None

    def texto(self, mentiras: dict) -> str:
        nombre = mentiras[self.mentira_id].nombre if self.mentira_id else ""
        return self.carta.texto.format(mentira=nombre)

    def a_dict(self, mentiras: dict) -> dict:
        """Versión enviable al cliente (sin efectos internos)."""
        c = self.carta
        return {
            "id": c.id, "nombre": c.nombre, "texto": self.texto(mentiras),
            "riesgo": c.riesgo, "tipo": c.tipo,
            "mentira": mentiras[self.mentira_id].nombre if self.mentira_id else None,
        }


def cargar_cartas(jugador: str):
    """Devuelve (lista_de_cartas, carta_pasiva) del jugador 'A' o 'B'."""
    datos = cargar_datos(f"cartas_{jugador}.json")
    return [Carta(**c) for c in datos["cartas"]], Carta(**datos["pasiva"])


def validar_carta(carta: Carta, ids_nodos: set, ids_mentiras: set) -> list:
    """Devuelve una lista de errores (vacía si la carta es válida)."""
    errores = []
    if carta.mentira not in (None, "@auto") and carta.mentira not in ids_mentiras:
        errores.append(f"{carta.id}: mentira desconocida '{carta.mentira}'")
    for ef in carta.efectos:
        tipo = ef.get("tipo")
        if tipo not in EFECTOS_VALIDOS:
            errores.append(f"{carta.id}: efecto desconocido '{tipo}'")
            continue
        faltan = EFECTOS_VALIDOS[tipo] - set(ef)
        if faltan:
            errores.append(f"{carta.id}: al efecto '{tipo}' le faltan {sorted(faltan)}")
        if tipo == "sembrar" and carta.mentira is None:
            errores.append(f"{carta.id}: siembra pero no define 'mentira'")
        for obj in ef.get("a", []):
            if obj not in ids_nodos and obj not in TOKENS_OBJETIVO:
                errores.append(f"{carta.id}: objetivo desconocido '{obj}'")
    return errores
