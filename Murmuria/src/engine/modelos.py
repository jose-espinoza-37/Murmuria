"""Modelos de datos del juego: Nodo, Mentira, Estado, Pueblo."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .config import cargar_datos

IDS_MASA = ("plaza", "clientes")


def capitalizar(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


@dataclass
class Nodo:
    id: str
    nombre: str
    grupo: str                      # "fijo" | "comerciante" | "masa"
    pos: tuple
    confianza_A: float              # cuánto cree lo que A le cuenta (0-100)
    confianza_B: float              # cuánto confía en B (0-100)
    sospecha_A: float = 0.0         # oculta
    favor_A: float = 0.0
    es_B: bool = False              # SOLO el motor lo sabe
    creencia: dict = field(default_factory=dict)    # mentira_id -> 0..100
    fuentes: dict = field(default_factory=dict)     # mentira_id -> set(fuentes distintas)
    conexiones: list = field(default_factory=list)  # [(nodo_id, peso)]

    def valor(self, mentira_id: str) -> float:
        return self.creencia.get(mentira_id, 0.0)


@dataclass
class Mentira:
    id: str
    nombre: str
    textos: list                    # [v1 🟡, v2 🟠, v3 🔴]
    etiquetas: list
    dano_clientela: float           # daño semanal máximo a la clientela de B
    efecto_secundario: str = ""


@dataclass
class Estado:
    semana: int = 1
    dinero_A: float = 0.0
    stock_A: float = 0.0
    dinero_B: float = 0.0
    clientela_B: float = 0.0
    dureza_B: float = 0.0
    indicios_B: float = 0.0
    patrimonio0_A: float = 0.0
    patrimonio0_B: float = 0.0
    ingreso_A_ult: float = 0.0
    ingreso_B_ult: float = 0.0
    snapshot_prev: dict = field(default_factory=dict)   # creencias al final de la semana anterior


@dataclass
class Pueblo:
    nodos: dict
    mentiras: dict
    id_B: str

    def ids_grupo(self, grupo: str) -> list:
        return [n.id for n in self.nodos.values() if n.grupo == grupo]


def cargar_mentiras() -> dict:
    return {m["id"]: Mentira(**m) for m in cargar_datos("mentiras.json")}


def crear_pueblo(rng: random.Random) -> Pueblo:
    """Arma el pueblo: elige comerciantes al azar del pool y coloca a B en uno de ellos."""
    datos = cargar_datos("nodos.json")
    puestos = [n["id"] for n in datos["nodos"] if n["grupo"] == "comerciante"]
    nombres = rng.sample(datos["pool_comerciantes"], len(puestos))
    nombre_de = dict(zip(puestos, nombres))
    id_B = rng.choice(puestos)

    nodos = {}
    for n in datos["nodos"]:
        nodos[n["id"]] = Nodo(
            id=n["id"],
            nombre=nombre_de.get(n["id"], n["nombre"]),
            grupo=n["grupo"],
            pos=tuple(n["pos"]),
            confianza_A=float(n["confianza_A"]),
            confianza_B=float(n["confianza_B"]),
            es_B=(n["id"] == id_B),
        )
    for a, b, peso in datos["conexiones"]:
        nodos[a].conexiones.append((b, peso))
        nodos[b].conexiones.append((a, peso))
    return Pueblo(nodos=nodos, mentiras=cargar_mentiras(), id_B=id_B)


def crear_estado(cfg: dict) -> Estado:
    a, b, e = cfg["inicio"]["A"], cfg["inicio"]["B"], cfg["economia"]
    est = Estado(
        semana=1,
        dinero_A=a["dinero"], stock_A=a["stock"],
        dinero_B=b["dinero"], clientela_B=b["clientela"],
        dureza_B=b["dureza"], indicios_B=b["indicios"],
    )
    est.patrimonio0_A = patrimonio(est, cfg, "A")
    est.patrimonio0_B = patrimonio(est, cfg, "B")
    return est


def patrimonio(estado: Estado, cfg: dict, jugador: str) -> float:
    e = cfg["economia"]
    if jugador == "A":
        return estado.dinero_A + estado.stock_A * e["valor_stock_A"]
    return estado.dinero_B + estado.clientela_B * e["valor_clientela_B"]
