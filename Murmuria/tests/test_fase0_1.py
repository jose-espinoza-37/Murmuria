import random, copy
from engine.config import cargar_config
from engine.pueblo import construir_habitantes, construir_negocios, estado_visual
from engine.creencia import color, propagar, Siembra, base_directa
from engine.cartas import cargar_cartas, VOCABULARIO

CFG = cargar_config()


def test_config_claves():
    for k in ("rondas", "minimapa_s", "ventana_espera_s", "umbrales_color", "quiebra"):
        assert k in CFG
    assert CFG["rondas"] == 6 and CFG["minimapa_s"] == 10 and CFG["ventana_espera_s"] == 1.2


def test_pueblo():
    H = construir_habitantes(CFG)
    assert len(H) == 12
    assert sum(h.genero == "H" for h in H) == 6
    assert sum(h.genero == "H" for h in H[:6]) == 3 and sum(h.genero == "H" for h in H[6:]) == 3
    por = {h.id: dict(h.vecinos) for h in H}
    for a, vs in por.items():           # grafo simétrico y pesos en [0,1]
        for b, w in vs.items():
            assert por[b][a] == w and 0 <= w <= 1


def test_negocios_y_b_aleatorio():
    bs = set()
    for s in range(30):
        N, b = construir_negocios(CFG, random.Random(s))
        bs.add(b)
        assert len(N) == 6 and N["B"].nombre == b and "Iselda" in N
        assert sum(n.rol == "NPC" for n in N.values()) == 4
        assert N["A"].dinero == 400 and N["B"].dinero == 220
    assert len(bs) == 4


def test_colores():
    assert color(10) == "sin_influencia" and color(30) == "amarillo"
    assert color(55) == "naranja" and color(80) == "rojo"


def test_fuerza_base():
    assert base_directa(40, 1.2, 0, 0, False, CFG) == 48          # chismosa -> amarillo
    assert color(base_directa(40, 1.6, 0, 0, False, CFG)) == "naranja"   # boticario
    assert color(base_directa(18, 1.0, 0, 0, False, CFG)) == "sin_influencia"  # evidencia
    assert base_directa(40, 1.2, 0, 0, True, CFG) < 30            # delatado: sin influencia
    assert base_directa(40, 1.2, 0.5, 0, False, CFG) < 30         # resistencia


def _sim(seed=1, n=4, base=48.0, genero=None):
    H = construir_habitantes(CFG)
    ev = propagar(H, [Siembra("x", "robo", "boticario", n, genero, base)], CFG, random.Random(seed))
    return H, ev


def test_una_infeccion_por_mentira_y_ronda():
    H, ev = _sim()
    for h in H:
        cierres = [e for e in ev if e["tipo"] == "cierre" and e["a"] == h.id]
        assert len(cierres) <= 1


def test_propagacion_limitada_por_minimapa_y_ventana():
    H, ev = _sim()
    assert all(e["t"] <= CFG["minimapa_s"] for e in ev)
    contactos = [e for e in ev if e["tipo"] == "contacto"]
    directos = [e for e in contactos if isinstance(e["de"], str)]
    assert len(directos) == 4
    for e in ev:
        if e["tipo"] == "cierre":
            primero = min(c["t"] for c in contactos if c["a"] == e["a"])
            assert abs(e["t"] - primero - 1.2) < 0.02


def test_fuentes_multiples_se_suman_en_ventana():
    H, ev = _sim(base=64, n=4)
    # algún habitante recibió >1 contacto dentro de su ventana
    from collections import Counter
    c = Counter(e["a"] for e in ev if e["tipo"] == "contacto")
    assert max(c.values()) >= 2
    h = next(h for h in H if c[h.id] >= 2)
    suma = sum(e["delta"] for e in ev if e["tipo"] == "contacto" and e["a"] == h.id)
    assert abs(h.Lm["x"] - suma) < 0.6


def test_sin_influencia_no_propaga():
    H, ev = _sim(base=20)
    assert not any(e["tipo"] == "contacto" and not isinstance(e["de"], str) for e in ev)


def test_genero_chismosa():
    H, ev = _sim(genero="M")
    for e in ev:
        if e["tipo"] == "contacto" and isinstance(e["de"], str):
            assert H[e["a"] - 1].genero == "M"


def test_cartas_son_datos_validos():
    c = cargar_cartas()
    assert len(c["A"]) == 12 and len(c["B"]) == 12
    ids = [x["id"] for x in c["A"] + c["B"]]
    assert len(ids) == len(set(ids))
    for x in c["A"] + c["B"]:
        assert all(e["efecto"] in VOCABULARIO for e in x["efectos"])


def test_estado_visual():
    N, _ = construir_negocios(CFG, random.Random(1))
    n = N["B"]
    n.compras_ultima = n.compras_base
    assert estado_visual(n, CFG) == "excelente"
    n.compras_ultima = n.compras_base * 0.3
    assert estado_visual(n, CFG) == "malo"
    n.compras_ultima = 0
    assert estado_visual(n, CFG) == "critico"
    n.activo = False
    assert estado_visual(n, CFG) == "cerrado"
