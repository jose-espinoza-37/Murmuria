"""Informes: cada jugador recibe SU versión de lo ocurrido (información asimétrica)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

from .config import cargar_datos
from .creencia import EMOJI, color
from .modelos import capitalizar
from .resolucion import subidas_de_color


@dataclass
class Informe:
    jugador: str
    semana: int
    titulo: str
    lineas: list = field(default_factory=list)
    alertas: list = field(default_factory=list)   # resaltadas (combos, descubrimientos...)
    vista: dict = field(default_factory=dict)     # datos para dibujar el mapa

    def a_dict(self) -> dict:
        return asdict(self)


def informe_apertura(jugador: str) -> Informe:
    t = cargar_datos("textos/apertura.json")[jugador]
    return Informe(jugador=jugador, semana=1, titulo=t["titulo"], lineas=list(t["lineas"]))


def _icono_confianza(valor: float, cfg: dict) -> str:
    if valor >= cfg["confianza"]["alta"]:
        return "confiado"
    if valor <= cfg["confianza"]["baja"]:
        return "desconfiado"
    return "neutral"


def _conexiones(pueblo) -> list:
    vistas, res = set(), []
    for n in pueblo.nodos.values():
        for otro, peso in n.conexiones:
            clave = tuple(sorted((n.id, otro)))
            if clave not in vistas:
                vistas.add(clave)
                res.append([clave[0], clave[1], peso])
    return res


def _vista_A(partida) -> dict:
    p, e, cfg = partida.pueblo, partida.estado, partida.cfg
    nodos = []
    for n in p.nodos.values():
        puntos = []
        for mid, val in n.creencia.items():
            c = color(val, cfg)
            if c:
                puntos.append({"mentira": mid, "color": c})
        nodos.append({"id": n.id, "nombre": n.nombre, "grupo": n.grupo,
                      "pos": list(n.pos), "puntos": puntos})
    return {
        "nodos": nodos, "conexiones": _conexiones(p),
        "mentiras": [{"id": m.id, "nombre": m.nombre} for m in p.mentiras.values()],
        "caja": round(e.dinero_A), "stock": round(e.stock_A),
    }


def _vista_B(partida) -> dict:
    p, e, cfg = partida.pueblo, partida.estado, partida.cfg
    nodos = [{"id": n.id, "nombre": n.nombre, "grupo": n.grupo, "pos": list(n.pos),
              "confianza": _icono_confianza(n.confianza_B, cfg)} for n in p.nodos.values()]
    c = e.clientela_B
    local = "lleno" if c >= 0.75 else "normal" if c >= 0.5 else "flojo" if c >= 0.3 else "casi vacío"
    return {
        "nodos": nodos, "conexiones": _conexiones(p), "yo": p.id_B,
        "caja": round(e.dinero_B), "local": local, "indicios": int(e.indicios_B),
    }


def _informe_A(partida) -> Informe:
    p, e, cfg, res = partida.pueblo, partida.estado, partida.cfg, partida.ultimo_resultado
    inf = Informe("A", e.semana, f"Semana {e.semana}", vista=_vista_A(partida))
    inf.lineas.append(f"Tu caja: {e.dinero_A:.0f} (esta semana entraron {res.ingreso_A:+.0f}). Stock: {e.stock_A:.0f}.")
    cuentas = {"amarillo": 0, "naranja": 0, "rojo": 0}
    for n in p.nodos.values():
        mejor = max((color(v, cfg) or "" for v in n.creencia.values()),
                    key=lambda c: ["", "amarillo", "naranja", "rojo"].index(c), default="")
        if mejor:
            cuentas[mejor] += 1
    inf.lineas.append(
        f"Quienes repiten tus historias: {EMOJI['amarillo']}{cuentas['amarillo']} "
        f"{EMOJI['naranja']}{cuentas['naranja']} {EMOJI['rojo']}{cuentas['rojo']}."
    )
    for c in subidas_de_color(res):
        nodo, m = p.nodos[c["nodo"]], p.mentiras[c["mentira"]]
        nivel = {"amarillo": 0, "naranja": 1, "rojo": 2}[c["despues"]]
        inf.alertas.append(f"{capitalizar(nodo.nombre)}: «{m.textos[nivel]}» {EMOJI[c['despues']]}")
    return inf


def _informe_B(partida) -> Informe:
    p, e, cfg, res = partida.pueblo, partida.estado, partida.cfg, partida.ultimo_resultado
    inf = Informe("B", e.semana, f"Semana {e.semana}", vista=_vista_B(partida))
    delta = res.clientela_despues - res.clientela_antes
    if delta <= -0.04:
        inf.lineas.append("Hoy vino menos gente de lo normal.")
    elif delta >= 0.03:
        inf.lineas.append("Tu local se llenó más de lo esperado.")
    else:
        inf.lineas.append("El día en el puesto fue tranquilo.")
    if res.dano_clientela >= 0.02:
        inf.lineas.append("Una clienta te dijo que ya no está segura de comprar en este mercado.")
    inf.lineas.append(f"Tu caja: {e.dinero_B:.0f} (esta semana entraron {res.ingreso_B:+.0f}).")
    # Síntomas: algunos vecinos te miran con recelo (sin revelar qué creen ni de quién viene)
    recelosos = [n for n in p.nodos.values() if n.grupo != "masa" and n.id != p.id_B
                 and any(color(v, cfg) in ("naranja", "rojo") for v in n.creencia.values())]
    for n in recelosos[:2]:
        inf.lineas.append(f"{capitalizar(n.nombre)} te mira con recelo.")
    return inf


def generar_informe(partida, jugador: str) -> Informe:
    """Informe de inicio de semana: resume la semana que acaba de terminar."""
    if partida.ultimo_resultado is None:
        return informe_apertura(jugador)
    return _informe_A(partida) if jugador == "A" else _informe_B(partida)
