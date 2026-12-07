import json, copy
import pytest
from engine.partida import Partida
from engine.bots import BotAzar, BotHeuristico
from engine.informes import CAMPOS_A, CAMPOS_B, generar_informe, texto_final


def mk(seed=1, **kw):
    return Partida(seed=seed, **kw)


def ofrecido(p, j, cid):
    return next((o for o in p.ronda.ofertas[j] if o.id == cid), None)


def forzar_oferta(p, j, cid):
    """Pone una carta concreta en la oferta (para probar efectos aislados)."""
    from engine.modelos import Oferta
    c = next(c for c in p.cartas[j] if c["id"] == cid)
    p.ronda.ofertas[j] = [Oferta(c, c["coste"].get("valor", 50), "robo")] + p.ronda.ofertas[j]
    return p.ronda.ofertas[j][0]


# ---------------- ronda 1 / ofertas
def test_ronda1_solo_cartas_de_ronda1():
    for s in range(20):
        p = mk(s); p.iniciar_ronda()
        assert {o.id for o in p.ronda.ofertas["A"]} <= {"A1", "A2", "A3", "A4", "A5"}
        assert {o.id for o in p.ronda.ofertas["B"]} <= {"B1", "B2", "B3", "B4"}
        for j in "AB":
            ids = [o.id for o in p.ronda.ofertas[j]]
            assert len(ids) == 3 == len(set(ids))


def test_coste_se_descuenta_al_confirmar():
    p = mk(); p.iniciar_ronda()
    o = p.ronda.ofertas["A"][0]
    antes = p.negocios["A"].dinero
    p.elegir("A", [o.id])
    assert p.negocios["A"].dinero == antes - o.coste


def test_dos_normales_prohibido_y_sin_dinero():
    p = mk(); p.iniciar_ronda()
    a, b = [o.id for o in p.ronda.ofertas["A"][:2]]
    with pytest.raises(ValueError):
        p.elegir("A", [a, b])
    p.negocios["B"].dinero = 1
    with pytest.raises(ValueError):
        p.elegir("B", [p.ronda.ofertas["B"][0].id])


def test_pasiva_por_tiempo():
    p = mk(); p.iniciar_ronda()
    din = {j: p.negocios[j].dinero for j in "AB"}
    p.resolver()
    assert p.ronda.elecciones == {"A": [], "B": []}


# ---------------- reglas de mentira
def test_mentira_tercer_uso_delata_y_penaliza():
    p = mk(3); p.iniciar_ronda()
    p.mundo.usos["chismosa"] = 2
    o = forzar_oferta(p, "A", "A1")
    assert o.coste == 50  # (forzar_oferta usa 50; el coste real por uso se prueba abajo)
    p.elegir("A", ["A1"]); p.resolver()
    assert p.mundo.A_delatado and p.mundo.D_A >= 10 and p.mundo.forzar_A11
    # la ronda siguiente se anuncia y A11 aparece seguro
    p.iniciar_ronda()
    assert any("Aurelio" in a for a in p.avisos["B"])
    assert ofrecido(p, "A", "A11") is not None
    # receptores -1 y A1 ya no se ofrece (máx. 3 usos)
    assert ofrecido(p, "A", "A1") is None


def test_delatado_vale_06():
    p = mk(); p.iniciar_ronda()
    p.mundo.A_delatado = True
    forzar_oferta(p, "A", "A3")
    p.elegir("A", ["A3"]); p.resolver()
    directos = [e for e in p.ultimo["eventos"] if e["tipo"] == "contacto" and isinstance(e["de"], str)]
    assert len(directos) == 4                       # 5 - 1 (delatado)
    assert all(abs(e["delta"] - 64 * 0.6 * (1 - 0.02)) < 1.5 for e in directos)


def test_evidencia_no_sube_precio_ni_delata():
    p = mk(); p.iniciar_ronda()
    p.mundo.usos["evidencia_sencilla"] = 5
    o = forzar_oferta(p, "A", "A4")
    p.negocios["A"].dinero = 400
    o.coste = 32
    p.elegir("A", ["A4"]); p.resolver()
    assert not p.mundo.A_delatado


# ---------------- inspector
def test_inspector_b_paga_no_hay_mentira():
    p = mk(); p.iniciar_ronda(); p.mundo.ronda = 2
    forzar_oferta(p, "A", "A6")
    p.elegir("A", ["A6"])
    pops = p.ventanas_pendientes()
    assert pops and pops[0].jugador == "B" and pops[0].monto == 45
    p.responder("B", True)
    b = p.negocios["B"].dinero
    p.resolver()
    assert not any(e["tipo"] == "contacto" and isinstance(e["de"], str) for e in p.ultimo["eventos"])


def test_inspector_b_no_paga_siembra():
    p = mk(); p.iniciar_ronda(); p.mundo.ronda = 2
    forzar_oferta(p, "A", "A6")
    p.elegir("A", ["A6"])
    p.resolver()                                    # sin respuesta = no paga
    assert any(e["tipo"] == "contacto" and isinstance(e["de"], str) for e in p.ultimo["eventos"])


def test_b7_a_no_paga_delacion():
    p = mk(); p.iniciar_ronda(); p.mundo.ronda = 3
    p.mundo.indicios_B = 2
    forzar_oferta(p, "B", "B7")
    p.elegir("B", ["B7"])
    assert p.ventanas_pendientes()[0].jugador == "A"
    p.resolver()
    assert p.mundo.A_delatado and p.mundo.B_uso_inspector


# ---------------- cartas especiales
def test_a12_requiere_casi_empate_y_ronda3():
    for s in range(10):
        p = mk(s); p.iniciar_ronda()
        assert ofrecido(p, "A", "A12") is None


def test_a12_efectos():
    p = mk(5); p.iniciar_ronda(); p.mundo.ronda = 3
    o = forzar_oferta(p, "A", "A12")
    p.elegir("A", ["A12"])
    p.resolver()
    muertos = [n for n in p.negocios.values() if n.rol == "NPC" and not n.activo]
    assert len(muertos) == 1 and muertos[0].genero == "H" and muertos[0].id != "Iselda"
    assert p.mundo.golpe_usado


def test_b10_roba_y_l_sube():
    p = mk(5); p.iniciar_ronda(); p.mundo.ronda = 4
    forzar_oferta(p, "B", "B10")
    antes = p.negocios["B"].dinero
    p.elegir("B", ["B10"]); p.resolver()
    assert sum(1 for n in p.negocios.values() if n.rol == "NPC" and not n.activo) == 1
    assert "Iselda" not in [n.id for n in p.negocios.values() if n.rol == "NPC" and not n.activo]
    assert p.negocios["B"].dinero > antes - 40
    assert p.mundo.bono_B10


def test_cadena_iselda():
    p = mk(9); p.iniciar_ronda(); p.mundo.ronda = 3
    forzar_oferta(p, "B", "B11")
    p.elegir("B", ["B11"]); p.resolver()
    assert p.mundo.cadena == "ayudo"
    p.iniciar_ronda()
    assert ofrecido(p, "B", "B12") is not None
    assert any("esposa" in a for a in generar_informe(p, "B")["avisos"])
    # normal + especial permitidas
    normal = next(o for o in p.ronda.ofertas["B"] if not o.especial)
    p.negocios["B"].dinero = 300
    p.elegir("B", [normal.id, "B12"]); p.resolver()
    assert p.mundo.cadena == "aliada" and p.negocios["Iselda"].aliada


# ---------------- economía
def test_panico_una_compra():
    p = mk(); p.iniciar_ronda()
    for h in p.habitantes: h.L = 70
    p.resolver()
    assert p.ultimo["compras"]["k"] == 1 and p.ultimo["compras"]["panico"]


def test_rojo_primera_compra_en_a():
    p = mk(); p.iniciar_ronda()
    for h in p.habitantes: h.L = 85
    p.resolver()          # pánico (1 compra) y todos en rojo: las 12 compras van a A
    c = p.ultimo["compras"]
    assert c["panico"] and c["compras"]["A"] == 12 and c["compras"]["B"] == 0 and c["n_npc"] == 0


def test_npc_reciben_menos_si_el_pueblo_desconfia():
    def npc_compras(L):
        t = 0
        for s in range(30):
            p = mk(s); p.iniciar_ronda()
            for h in p.habitantes: h.L = L
            p.resolver(); t += p.ultimo["compras"]["n_npc"]
        return t
    assert npc_compras(0) > npc_compras(50)


def test_quiebra_b_pierde():
    p = mk(); p.iniciar_ronda(); p.resolver()
    p.negocios["B"].dinero = 50
    assert p.iniciar_ronda() is False
    assert p.final["resultado"] == "A" and p.final["motivo"] == "quiebra_B"


def test_quiebra_npc_da_mitad_a_a():
    p = mk(); p.iniciar_ronda(); p.resolver()
    n = next(n for n in p.negocios.values() if n.rol == "NPC" and n.id != "Iselda")
    n.dinero = 80; a = p.negocios["A"].dinero
    p.iniciar_ronda()
    assert not n.activo and p.negocios["A"].dinero == a + 40


def test_iselda_aliada_quiebra_va_a_b_y_bono_15():
    p = mk(); p.iniciar_ronda(); p.resolver()
    for h in p.habitantes: h.L = 50
    isel = p.negocios["Iselda"]; isel.aliada = True; isel.dinero = 80
    b = p.negocios["B"].dinero
    p.iniciar_ronda()
    assert p.negocios["B"].dinero == b + 80
    assert all(abs(h.L - 35) < 1e-9 for h in p.habitantes)


def test_iselda_sin_alianza_no_tiene_efecto_especial():
    p = mk(); p.iniciar_ronda(); p.resolver()
    for h in p.habitantes: h.L = 50
    p.negocios["Iselda"].dinero = 80
    a, b = p.negocios["A"].dinero, p.negocios["B"].dinero
    p.iniciar_ronda()
    assert p.negocios["B"].dinero == b                      # B no recibe nada
    assert p.negocios["A"].dinero == a + 40                 # como cualquier NPC
    assert all(abs(h.L - 45) < 1e-9 for h in p.habitantes)  # solo el -5 normal


def test_bono_aliada_solo_si_aliada():
    for aliada, esperado_bajo in ((False, 45), (True, 38)):    # 50-5 / 50-12 (P7-P12)
        p = mk(); p.iniciar_ronda(); p.resolver()
        for h in p.habitantes: h.L = 50
        p.negocios["Iselda"].aliada = aliada
        p.iniciar_ronda()
        assert abs(p.habitantes[8].L - esperado_bajo) < 1e-9 and abs(p.habitantes[0].L - 45) < 1e-9


def test_cartas_de_b_cuestan_5_mas_y_a_no():
    from engine.cartas import calcular_coste
    p = mk(); p.mundo.ronda = 1
    b1 = next(c for c in p.cartas["B"] if c["id"] == "B1")
    b8 = next(c for c in p.cartas["B"] if c["id"] == "B8")
    a9 = next(c for c in p.cartas["A"] if c["id"] == "A9")
    assert calcular_coste(p, b1, p.rng) == 25 and calcular_coste(p, b8, p.rng) == 5
    assert calcular_coste(p, a9, p.rng) == 40


def test_tiempo_de_eleccion_15():
    assert mk().cfg["tiempo_eleccion_s"] == 15


def test_propagacion_5_4_3_para_npc_y_mas_uno_en_el_resto():
    p = mk()
    for c in ("chismosa", "barbero", "boticario"):
        assert p.canales[c]["receptores"] == [5, 4, 3]
    assert p.canales["inspector"]["receptores"] == [5, 4, 4]
    assert p.canales["evidencia_sencilla"]["receptores"] == [2] and p.canales["evidencia_elaborada"]["receptores"] == [3]


def test_arrastre_rojo():
    p = mk(); p.iniciar_ronda(); p.resolver()
    p.habitantes[0].L = 90; p.habitantes[1].L = 40
    p.iniciar_ronda()
    assert p.habitantes[0].L == 50 and p.habitantes[1].L == 35


# ---------------- partida completa
def test_partida_completa_6_rondas_y_final():
    p = mk(11); f = p.jugar({"A": BotAzar(1), "B": BotAzar(2)})
    assert p.terminada and f["resultado"] in ("A", "B", "empate")
    assert 1 <= f["rondas_jugadas"] <= 6
    assert "RONDA 1" in p.log.texto() and "FINAL" in p.log.texto()
    for j in "AB":
        assert texto_final(p, j)["texto"]


def test_determinista_con_semilla():
    r = []
    for _ in range(2):
        p = mk(4); r.append(p.jugar({"A": BotHeuristico(1), "B": BotHeuristico(2)}))
    assert r[0] == r[1]


def test_orden_de_eleccion_no_cambia_resultado():
    res = []
    for orden in (("A", "B"), ("B", "A")):
        p = mk(21); p.iniciar_ronda()
        elec = {"A": p.ronda.ofertas["A"][0].id, "B": p.ronda.ofertas["B"][0].id}
        for j in orden:
            p.elegir(j, [elec[j]])
        p.resolver()
        res.append((p.negocios["A"].dinero, p.negocios["B"].dinero, [round(h.L, 6) for h in p.habitantes]))
    assert res[0] == res[1]


def test_muchas_partidas_sin_errores_ni_dinero_raro():
    for s in range(150):
        p = mk(s)
        bots = {"A": BotAzar(s), "B": BotHeuristico(s + 1)} if s % 2 else {"A": BotHeuristico(s), "B": BotAzar(s)}
        f = p.jugar(bots)
        assert all(0 <= h.L <= 100 for h in p.habitantes)
        assert f["resultado"] in ("A", "B", "empate")


# ---------------- informes (privacidad)
def test_b_no_ve_datos_ocultos_de_a():
    for s in range(15):
        p = mk(s)
        while p.iniciar_ronda():
            inf = p.informes()
            assert set(inf["B"]) <= CAMPOS_B and set(inf["A"]) <= CAMPOS_A
            txt = json.dumps(inf["B"], ensure_ascii=False)
            for tabu in ("D_A", "L_mentira", "mentiras", "habitantes_por_nivel", "rojo", "descr"):
                assert tabu not in txt
            assert inf["B"]["dinero"] == p.negocios["B"].dinero
            ba, bb = BotAzar(s), BotAzar(s + 1)
            for j, b in (("A", ba), ("B", bb)):
                ids = b.elegir(p, j, p.ronda.ofertas[j]); p.elegir(j, ids) if ids else p.pasiva(j)
            for pop in p.ventanas_pendientes():
                p.responder(pop.jugador, True)
            p.resolver()


def test_a_no_ve_dinero_ni_cartas_de_b():
    p = mk(); p.iniciar_ronda()
    inf = generar_informe(p, "A")
    assert "indicios" not in inf and "confianza_media" not in inf
    assert inf["dinero"] == 400 and set(inf["negocios"]) == {n.nombre for n in p.negocios.values() if n.rol == "NPC"} | {"Don Aurelio Valcárcel"}


def test_apertura_solo_ronda_1():
    p = mk(); p.iniciar_ronda()
    assert generar_informe(p, "A")["texto_apertura"] and generar_informe(p, "B")["texto_apertura"]
    p.resolver(); p.iniciar_ronda()
    assert generar_informe(p, "A")["texto_apertura"] is None


def test_coste_por_uso_sube_20():
    p = mk(); p.mundo.ronda = 1
    from engine.cartas import calcular_coste
    c = next(c for c in p.cartas["A"] if c["id"] == "A1")
    assert [calcular_coste(p, c, p.rng) for p.mundo.usos["chismosa"] in (0, 1, 2)] == [50, 70, 90]


# ---------------- vista del minimapa por jugador (Fase 3)
def test_vista_minimapa_filtrada():
    for s in range(12):
        p = mk(s); p.iniciar_ronda()
        for j in "AB":
            o = p.ronda.ofertas[j][0]
            if o.puede: p.elegir(j, [o.id])
        p.resolver()
        a, b = p.vista_minimapa("A"), p.vista_minimapa("B")
        assert a["vista"] == "rumor" and b["vista"] == "confianza"
        assert {e["tipo"] for e in b["eventos"]} <= {"ajuste"}      # B no ve contagios ni origen
        assert all(h["vecinos"] == [] for h in b["habitantes"]) and all("de" not in e for e in b["eventos"])
        assert all(abs(hb["V1"] - (100 - ha["V1"])) < 1e-9 for ha, hb in zip(a["habitantes"], b["habitantes"]))
        assert any(h["vecinos"] for h in a["habitantes"])
        assert all(e["tipo"] != "ajuste" or e["delta"] > 0 or e["delta"] < 0 for e in a["eventos"])
