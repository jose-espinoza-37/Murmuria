"""Genera las 3 cartas de cada ronda siguiendo las reglas del diseño (§3, §13)."""
from __future__ import annotations

from .cartas import CartaOfrecida


def _muestra_ponderada(items, pesos, k, rng):
    items, pesos, res = list(items), list(pesos), []
    for _ in range(min(k, len(items))):
        i = rng.choices(range(len(items)), weights=pesos)[0]
        res.append(items.pop(i))
        pesos.pop(i)
    return res


def _elegir_A(semana, elig, n, rng):
    malas = [c for c in elig if c.categoria == "mala"]
    if semana == 1:                                   # solo mala acción
        return rng.sample(malas, min(n, len(malas)))
    primera = rng.choice(malas)                       # al menos una mala acción
    resto = [c for c in elig if c is not primera]
    return [primera] + rng.sample(resto, min(n - 1, len(resto)))


def _elegir_B(semana, elig, n, cfg, rng):
    buenas = [c for c in elig if c.categoria == "buena"]
    if semana == 1:                                   # solo buenas acciones
        return rng.sample(buenas, min(n, len(buenas)))
    if semana < cfg["generador"]["semana_tardia"]:    # par honesto / sucio
        sucia = rng.choice([c for c in elig if c.categoria == "sucia"])
        buena = rng.choice(buenas)
        honestas = [c for c in elig if c.categoria in ("buena", "media") and c is not buena]
        return [sucia, buena, rng.choice(honestas)]
    # semana 4+: puede no haber opción limpia; sucias y traiciones pesan más
    peso = cfg["generador"]["peso_sucia_tardia"]
    pesos = [peso if c.categoria in ("sucia", "traicion") else 1.0 for c in elig]
    return _muestra_ponderada(elig, pesos, n, rng)


def ofrecer_cartas(jugador, semana, cartas, mentiras_ids, cfg, rng) -> list:
    n = cfg["cartas_por_ronda"]
    elig = [c for c in cartas if c.semana_min <= semana]
    elegidas = _elegir_A(semana, elig, n, rng) if jugador == "A" else _elegir_B(semana, elig, n, cfg, rng)
    rng.shuffle(elegidas)

    usadas, ofrecidas = set(), []
    for c in elegidas:
        mid = c.mentira
        if mid == "@auto":                            # asigna una mentira (evita repetir en la ronda)
            libres = [m for m in mentiras_ids if m not in usadas] or list(mentiras_ids)
            mid = rng.choice(libres)
        if mid:
            usadas.add(mid)
        ofrecidas.append(CartaOfrecida(c, mid))
    return ofrecidas
