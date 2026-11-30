"""Resolución simultánea de la semana: ambas acciones a la vez, luego propagación y efectos."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .creencia import (
    ORDEN_COLOR, calcular_creencia, cantidad_siembra, color, decaer, propagar,
)

_CAMPO_ESTADO = {
    "cambiar_dinero": None,                 # depende del jugador
    "cambiar_stock": "stock_A",
    "cambiar_clientela": "clientela_B",
    "cambiar_dureza": "dureza_B",
    "cambiar_indicios": "indicios_B",
}
_CAMPO_NODO = {
    "cambiar_confianza_A": "confianza_A",
    "cambiar_confianza_B": "confianza_B",
    "cambiar_sospecha": "sospecha_A",
    "cambiar_favor": "favor_A",
}


@dataclass
class Cambios:
    estado: dict = field(default_factory=lambda: defaultdict(float))
    nodos: dict = field(default_factory=lambda: defaultdict(float))
    siembras: list = field(default_factory=list)       # (nodo_id, mentira, fuerza, fuente)
    reducciones: list = field(default_factory=list)    # (nodo_id, delta)


@dataclass
class ResultadoSemana:
    semana: int
    carta_A: str
    carta_B: str
    cambios_color: list
    creencia_antes: dict
    creencia_despues: dict
    dano_clientela: float
    clientela_antes: float
    clientela_despues: float
    ingreso_A: float
    ingreso_B: float


def resolver_objetivos(pueblo, a: list) -> list:
    ids = []
    for obj in a:
        if obj == "@comerciantes":
            ids += pueblo.ids_grupo("comerciante")
        elif obj == "@otros_comerciantes":
            ids += [i for i in pueblo.ids_grupo("comerciante") if i != pueblo.id_B]
        elif obj == "@masa":
            ids += pueblo.ids_grupo("masa")
        elif obj == "@fijos":
            ids += pueblo.ids_grupo("fijo")
        elif obj == "@todos":
            ids += list(pueblo.nodos)
        else:
            ids.append(obj)
    return list(dict.fromkeys(ids))        # sin repetidos, conserva el orden


def acumular_efectos(pueblo, oferta, jugador: str, cambios: Cambios) -> None:
    carta = oferta.carta
    for ef in carta.efectos:
        t = ef["tipo"]
        if t == "sembrar":
            for nid in resolver_objetivos(pueblo, ef["a"]):
                cambios.siembras.append((nid, oferta.mentira_id, ef["fuerza"], "carta:" + carta.id))
        elif t == "cambiar_dinero":
            cambios.estado["dinero_" + ef.get("jugador", jugador)] += ef["delta"]
        elif t in _CAMPO_ESTADO:
            cambios.estado[_CAMPO_ESTADO[t]] += ef["delta"]
        elif t in _CAMPO_NODO:
            for nid in resolver_objetivos(pueblo, ef["a"]):
                cambios.nodos[(nid, _CAMPO_NODO[t])] += ef["delta"]
        elif t == "reducir_creencia":
            for nid in resolver_objetivos(pueblo, ef["a"]):
                cambios.reducciones.append((nid, ef["delta"]))
        else:
            raise ValueError(f"Efecto desconocido: {t}")


def calcular_dano(pueblo, snapshot: dict, cfg: dict) -> float:
    """Daño a la clientela de B según la creencia de la semana ANTERIOR (retardo de una semana)."""
    ef = cfg["efecto_real"]
    pc, pp = ef["peso_clientes"], ef["peso_plaza"]
    total = 0.0
    for mid, m in pueblo.mentiras.items():
        c = snapshot.get("clientes", {}).get(mid, 0.0)
        p = snapshot.get("plaza", {}).get(mid, 0.0)
        total += m.dano_clientela * (pc * c + pp * p) / ((pc + pp) * 100.0)
    return total


def calcular_ingresos(pueblo, estado, cfg: dict):
    e = cfg["economia"]
    masa = [pueblo.nodos[i] for i in pueblo.ids_grupo("masa")]
    conf = sum(n.confianza_B for n in masa) / len(masa)
    ingreso_B = estado.clientela_B * e["ingreso_max_B"] * (0.5 + conf / 100.0)
    perdida_B = cfg["inicio"]["B"]["clientela"] - estado.clientela_B
    ingreso_A = max(0.0, e["ingreso_base_A"] + perdida_B * e["ingreso_max_B"] * e["captura_A"])
    return ingreso_A, ingreso_B


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def resolver_semana(pueblo, estado, cfg, oferta_A, oferta_B, invertir_orden=False) -> ResultadoSemana:
    """Aplica ambas cartas a la vez. Orden fijo de fases, así A/B no cambia el resultado."""
    antes = {nid: dict(n.creencia) for nid, n in pueblo.nodos.items()}
    clientela_antes = estado.clientela_B

    # 1) Acumular los efectos de ambas cartas (sumas conmutativas)
    cambios = Cambios()
    pares = [("A", oferta_A), ("B", oferta_B)]
    if invertir_orden:
        pares.reverse()
    for jugador, oferta in pares:
        acumular_efectos(pueblo, oferta, jugador, cambios)

    # 2) Aplicar cambios de estado y de nodos
    for campo, delta in cambios.estado.items():
        setattr(estado, campo, getattr(estado, campo) + delta)
    for (nid, campo), delta in cambios.nodos.items():
        n = pueblo.nodos[nid]
        setattr(n, campo, getattr(n, campo) + delta)
    for n in pueblo.nodos.values():                     # confianza y sospecha entre 0 y 100
        n.confianza_A = _clamp(n.confianza_A, 0, 100)
        n.confianza_B = _clamp(n.confianza_B, 0, 100)
        n.sospecha_A = _clamp(n.sospecha_A, 0, 100)
        n.favor_A = max(0.0, n.favor_A)

    # 3) Siembras (todas juntas por nodo y mentira) y desmentidos
    reforzados = set()
    grupos = defaultdict(list)
    for nid, mid, fuerza, fuente in cambios.siembras:
        grupos[(nid, mid)].append((fuente, cantidad_siembra(pueblo.nodos[nid], fuerza) * cfg.get("siembra_escala", 1.0)))
    sat = cfg.get("siembra_saturacion", 0.0)            # cuanto más convencido, menos suma otra siembra
    for (nid, mid), aportes in grupos.items():
        nodo = pueblo.nodos[nid]
        k = max(0.0, 1.0 - sat * nodo.valor(mid) / 100.0)
        calcular_creencia(nodo, mid, [(f, c * k) for f, c in aportes], cfg)
        reforzados.add((nid, mid))
    for nid, delta in cambios.reducciones:
        n = pueblo.nodos[nid]
        for mid in list(n.creencia):
            nuevo = n.creencia[mid] - delta
            if nuevo <= 0:
                del n.creencia[mid]
                n.fuentes.pop(mid, None)
            else:
                n.creencia[mid] = nuevo

    # 4) Propagación y decaimiento
    propagar(pueblo, cfg, reforzados)
    decaer(pueblo, cfg, reforzados)

    # 5) Efecto real (con retardo) e ingresos
    dano = calcular_dano(pueblo, estado.snapshot_prev, cfg)
    e = cfg["economia"]
    estado.clientela_B = _clamp(estado.clientela_B - dano, e["clientela_min"], e["clientela_max"])
    estado.dureza_B = max(0.0, estado.dureza_B)
    estado.stock_A = max(0.0, estado.stock_A)
    ingreso_A, ingreso_B = calcular_ingresos(pueblo, estado, cfg)
    estado.dinero_A += ingreso_A
    estado.dinero_B += ingreso_B
    estado.ingreso_A_ult, estado.ingreso_B_ult = ingreso_A, ingreso_B

    # 6) Registrar cambios de color y guardar la "foto" para la semana siguiente
    despues = {nid: dict(n.creencia) for nid, n in pueblo.nodos.items()}
    cambios_color = []
    for nid in pueblo.nodos:
        for mid in set(antes[nid]) | set(despues[nid]):
            va, vd = antes[nid].get(mid, 0.0), despues[nid].get(mid, 0.0)
            ca, cd = color(va, cfg), color(vd, cfg)
            if ca != cd:
                cambios_color.append({"nodo": nid, "mentira": mid, "antes": ca, "despues": cd,
                                      "valor_antes": va, "valor_despues": vd})
    estado.snapshot_prev = despues

    return ResultadoSemana(
        semana=estado.semana, carta_A=oferta_A.carta.nombre, carta_B=oferta_B.carta.nombre,
        cambios_color=cambios_color, creencia_antes=antes, creencia_despues=despues,
        dano_clientela=dano, clientela_antes=clientela_antes, clientela_despues=estado.clientela_B,
        ingreso_A=ingreso_A, ingreso_B=ingreso_B,
    )


def subidas_de_color(resultado) -> list:
    """Cambios de color que son 'subidas' (para notificar a A)."""
    return [c for c in resultado.cambios_color if ORDEN_COLOR[c["despues"]] > ORDEN_COLOR[c["antes"]]]
