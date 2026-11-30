"""Corazón del juego: creencia, colores, fuentes múltiples, propagación y decaimiento."""
from __future__ import annotations

ORDEN_COLOR = {None: 0, "amarillo": 1, "naranja": 2, "rojo": 3}
EMOJI = {None: "", "amarillo": "🟡", "naranja": "🟠", "rojo": "🔴"}


def color(valor: float, cfg: dict):
    u = cfg["umbrales"]
    if valor >= u["rojo"]:
        return "rojo"
    if valor >= u["naranja"]:
        return "naranja"
    if valor >= u["amarillo"]:
        return "amarillo"
    return None


def multiplicador_fuentes(n_fuentes: int, cfg: dict) -> float:
    tabla = cfg["multiplicador_fuentes"]
    if n_fuentes <= 0:
        return 1.0
    tope = max(int(k) for k in tabla)
    return tabla[str(min(n_fuentes, tope))]


def calcular_creencia(nodo, mentira_id: str, aportes: list, cfg: dict) -> float:
    """Suma varios aportes [(fuente, cantidad)] a la creencia de un nodo.

    Registra las fuentes (distintas) y aplica el multiplicador x1 / x1.5 / x2.
    Devuelve cuánto subió la creencia. El color se obtiene con color(nodo.valor(...)).
    """
    if not aportes:
        return 0.0
    fuentes = nodo.fuentes.setdefault(mentira_id, set())
    for fuente, _ in aportes:
        fuentes.add(fuente)
    mult = multiplicador_fuentes(len(fuentes), cfg)
    total = sum(c for _, c in aportes) * mult
    antes = nodo.creencia.get(mentira_id, 0.0)
    despues = min(100.0, antes + total)
    nodo.creencia[mentira_id] = despues
    return despues - antes


def cantidad_siembra(nodo, fuerza: float) -> float:
    """Sembrar: creencia += fuerza_carta × confianza_del_nodo_en_A."""
    return fuerza * nodo.confianza_A / 100.0


def propagar(pueblo, cfg: dict, reforzados: set) -> None:
    """Un paso de propagación (síncrono). Anota en 'reforzados' los (nodo, mentira) que recibieron algo."""
    p = cfg["propagacion"]
    aportes: dict = {}
    for mid in pueblo.mentiras:
        for nodo in pueblo.nodos.values():
            val = nodo.valor(mid)
            if val >= p["umbral_contagio"]:
                for vecino_id, peso in nodo.conexiones:
                    aportes.setdefault((vecino_id, mid), []).append(
                        (nodo.id, p["factor"] * val * peso)
                    )
    for (vecino_id, mid), lista in aportes.items():
        calcular_creencia(pueblo.nodos[vecino_id], mid, lista, cfg)
        reforzados.add((vecino_id, mid))


def decaer(pueblo, cfg: dict, reforzados: set) -> None:
    """Sin refuerzo, pierde creencia cada semana. Lo que está en 🔴 se sostiene solo."""
    decae = cfg["propagacion"]["decaimiento_semanal"]
    rojo = cfg["umbrales"]["rojo"]
    for nodo in pueblo.nodos.values():
        for mid in list(nodo.creencia):
            if (nodo.id, mid) in reforzados:
                continue
            val = nodo.creencia[mid]
            if val >= rojo:
                continue
            nuevo = max(0.0, val - decae)
            if nuevo <= 0:
                del nodo.creencia[mid]
                nodo.fuentes.pop(mid, None)
            else:
                nodo.creencia[mid] = nuevo
