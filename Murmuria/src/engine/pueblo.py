"""Construcción del pueblo: habitantes (grafo) y negocios."""
from .config import cargar_datos
from .modelos import Habitante, Negocio


def construir_habitantes(cfg=None):
    d = cargar_datos("habitantes.json")
    hab = {x["id"]: Habitante(id=x["id"], genero=x["genero"]) for x in d["habitantes"]}
    mult = (cfg or {}).get("conexion_mult", 1.0)
    for a, b, w in d["conexiones"]:
        w = min(1.0, w * mult)
        hab[a].vecinos.append((b, w))
        hab[b].vecinos.append((a, w))
    return [hab[i] for i in sorted(hab)]


def construir_negocios(cfg, rng, nombre_B=None):
    c = cargar_datos("comerciantes.json")
    hombres = c["hombres"]
    nombre_B = nombre_B or rng.choice(hombres)
    if nombre_B not in hombres:
        raise ValueError("B debe ser uno de %s" % hombres)
    di, q = cfg["dinero_inicial"], cfg["quiebra"]
    N = {}
    N["A"] = Negocio("A", "Don Aurelio Valcárcel", "A", "H", di["A"], q["A"])
    N["B"] = Negocio("B", nombre_B, "B", "H", di["B"], q["B"])
    for h in hombres:
        if h != nombre_B:
            N[h] = Negocio(h, h, "NPC", "H", di["NPC"], q["NPC"])
    N[c["mujer"]] = Negocio(c["mujer"], c["mujer"], "NPC", "M", di["NPC"], q["NPC"])
    total = cfg["compras_por_habitante"] * len(construir_habitantes())
    r = cfg["reparto"]
    N["B"].compras_base = total * r["base_B"] / 100
    N["A"].compras_base = total * r["base_A"] / 100
    for n in N.values():
        if n.rol == "NPC":
            n.compras_base = total * 0.25 / 4
    return N, nombre_B


def estado_visual(negocio, cfg):
    """§15: aspecto según compras de la semana anterior vs. reparto inicial."""
    if not negocio.activo:
        return "cerrado"
    r = negocio.compras_ultima / max(1e-9, negocio.compras_base)
    u = cfg["estado_visual"]
    if r >= u[0]: return "excelente"
    if r >= u[1]: return "bueno"
    if r >= u[2]: return "regular"
    if r >= u[3]: return "malo"
    return "critico"
