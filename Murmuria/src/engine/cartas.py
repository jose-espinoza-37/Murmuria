from .config import cargar_datos
from .condiciones import REGISTRO, cumple
from .modelos import Oferta

VOCABULARIO = {
    "sembrar", "fijar_desconfianza", "desconfianza", "confianza", "reducir_desconfianza",
    "resistencia", "dinero", "descredito_A", "impulso", "ganancia_compra", "indicio",
    "revelar", "inspector", "quiebra", "transferir", "quitar_delacion",
    # extensiones necesarias para A12 / B10 / B11 / B12
    "tributo", "riesgo_delacion", "marcar_golpe", "bono_proxima", "cadena", "alianza",
}
LIES = ["producto_mal_estado", "escasez", "robo"]


def cargar_cartas():
    cartas = {"A": cargar_datos("cartas_A.json"), "B": cargar_datos("cartas_B.json")}
    for j, lista in cartas.items():
        for c in lista:
            for ef in c["efectos"]:
                assert ef["efecto"] in VOCABULARIO, (c["id"], ef["efecto"])
            for cond in c.get("condiciones", []):
                assert cond in REGISTRO, (c["id"], cond)
    return cartas


def calcular_coste(p, carta, rng, jugador=None):
    """Coste base de la carta + ajuste fijo por jugador (config 'ajuste_coste')."""
    base = _coste_base(p, carta, rng)
    jugador = jugador or ("A" if carta["id"].startswith("A") else "B")
    return base + p.cfg.get("ajuste_coste", {}).get(jugador, 0)


def _coste_base(p, carta, rng):
    s = carta["coste"]
    t = s["t"]
    if t == "fijo":
        return s["valor"]
    if t == "rango":
        return rng.randint(s["min"], s["max"])
    if t == "uso":
        k = p.mundo.usos.get(s["canal"], 0)
        return s["base"] + p.cfg_incremento * k
    if t == "inspector":
        i = p.cfg["inspector"]
        return i["base"] + i["incremento"] * p.mundo.usos_inspector_A
    raise ValueError(t)


def permitida(p, carta):
    m = p.mundo
    if m.ronda < carta["ronda_min"] or m.ronda > carta.get("ronda_max", 99):
        return False
    for e in carta["efectos"]:
        if e["efecto"] == "sembrar":
            mx = p.canales[e["canal"]]["max_usos"]
            if mx is not None and m.usos.get(e["canal"], 0) >= mx:
                return False
    return cumple(p, carta)


def sortear_ofertas(p, jugador):
    cartas = p.cartas[jugador]
    pool = [c for c in cartas if not c.get("especial") and permitida(p, c)]
    n = p.cfg["num_ofertas"]
    elegidas = []
    if jugador == "A" and p.mundo.forzar_A11 and p.mundo.A_delatado:
        a11 = next(c for c in pool if c["id"] == "A11")
        elegidas.append(a11)
        pool.remove(a11)
        p.mundo.forzar_A11 = False
    elegidas += p.rng.sample(pool, min(n - len(elegidas), len(pool)))
    # mentiras @auto: se procura que sean distintas
    mentiras = LIES[:]
    p.rng.shuffle(mentiras)
    ofertas, i = [], 0
    for c in elegidas:
        auto = any(e.get("mentira") == "@auto" for e in c["efectos"])
        ment = None
        if auto:
            ment = mentiras[i % 3]
            i += 1
        ofertas.append(Oferta(c, calcular_coste(p, c, p.rng), ment))
    for c in cartas:
        if c.get("especial") and permitida(p, c):
            ofertas.append(Oferta(c, calcular_coste(p, c, p.rng)))
    caja = p.negocios[jugador].dinero
    for o in ofertas:
        o.puede = o.coste <= caja
    return ofertas
