"""Estructuras de datos del motor."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Habitante:
    id: int
    genero: str                      # 'H' | 'M'
    vecinos: List[Tuple[int, float]] = field(default_factory=list)
    L: float = 0.0                   # desconfianza hacia B (T = 100 - L)
    Lm: Dict[str, float] = field(default_factory=dict)   # aporte por mentira (esta ronda)
    L_dir: float = 0.0               # efectos directos de A (no propagan)
    G_B: float = 0.0                 # confianza ganada por B (esta ronda)
    estado_mentira: Dict[str, str] = field(default_factory=dict)  # uid -> abierto|cerrado

    @property
    def T(self):
        return 100 - self.L

    def L_mentira(self):
        return sum(self.Lm.values()) + self.L_dir

    def reiniciar(self):
        self.Lm = {}
        self.L_dir = 0.0
        self.G_B = 0.0
        self.estado_mentira = {}


@dataclass
class Negocio:
    id: str
    nombre: str
    rol: str                         # 'A' | 'B' | 'NPC'
    genero: Optional[str]            # 'H' | 'M' | None
    dinero: int
    umbral_quiebra: int
    activo: bool = True
    aliada: bool = False
    compras_ultima: float = 0.0
    compras_base: float = 0.0
    por_carta: bool = False


@dataclass
class Mundo:
    ronda: int = 0
    D_A: int = 0
    A_delatado: bool = False
    rho: float = 0.0
    usos: Dict[str, int] = field(default_factory=dict)
    usos_inspector_A: int = 0
    B_uso_inspector: bool = False
    indicios_B: int = 0
    cadena: str = "ninguna"          # ninguna | ayudo | aliada
    ronda_B11: int = -99
    golpe_usado: bool = False
    forzar_A11: bool = False
    bono_B10: bool = False           # la próxima ronda L+5 en vez de -5
    ultimo_canal: Optional[str] = None


@dataclass
class Oferta:
    carta: dict
    coste: int
    mentira: Optional[str] = None
    puede: bool = True

    @property
    def id(self):
        return self.carta["id"]

    @property
    def especial(self):
        return bool(self.carta.get("especial"))


@dataclass
class Popup:
    jugador: str                     # quien debe responder
    tipo: str
    monto: int
    texto: str
