"""Bots simples para probar y simular partidas sin humanos."""
from __future__ import annotations

PREFERENCIAS = {
    ("A", "agresivo"): ["mala", "neutra"],
    ("A", "prudente"): ["neutra", "mala"],
    ("B", "agresivo"): ["traicion", "sucia", "media", "buena"],
    ("B", "prudente"): ["buena", "media", "sucia", "traicion"],
}
ESTILOS = ("aleatorio", "agresivo", "prudente")


def elegir(estilo: str, jugador: str, ofertas: list, rng) -> int:
    """Devuelve el índice de la carta elegida."""
    if estilo == "aleatorio":
        return rng.randrange(len(ofertas))
    orden = PREFERENCIAS[(jugador, estilo)]
    rango = lambda o: orden.index(o.carta.categoria) if o.carta.categoria in orden else len(orden)
    mejor = min(rango(o) for o in ofertas)
    candidatas = [i for i, o in enumerate(ofertas) if rango(o) == mejor]
    return rng.choice(candidatas)
