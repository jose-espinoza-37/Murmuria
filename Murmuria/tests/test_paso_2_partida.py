import random

from engine.bots import ESTILOS, elegir
from engine.partida import Partida


def _jugar_completa(seed, estilo_A="aleatorio", estilo_B="aleatorio"):
    p = Partida(seed=seed)
    rng = random.Random(seed)
    ofertas_vistas = {"A": [], "B": []}
    while not p.terminada:
        for j in "AB":
            ofertas_vistas[j].append((p.estado.semana, p.ofertas[j]))
        p.jugar_semana(elegir(estilo_A, "A", p.ofertas["A"], rng), elegir(estilo_B, "B", p.ofertas["B"], rng))
    return p, ofertas_vistas


def test_cada_jugador_ve_3_cartas_distintas_cada_semana():
    for seed in range(20):
        _, vistas = _jugar_completa(seed)
        for j in "AB":
            for _, ofertas in vistas[j]:
                assert len(ofertas) == 3
                assert len({o.carta.id for o in ofertas}) == 3


def test_semana_1_A_solo_mala_accion_y_B_solo_buenas():
    for seed in range(30):
        p = Partida(seed=seed)
        assert all(o.carta.categoria == "mala" for o in p.ofertas["A"])
        assert all(o.carta.categoria == "buena" for o in p.ofertas["B"])


def test_semanas_2_y_3_B_tiene_un_par_honesto_y_sucio():
    for seed in range(30):
        _, vistas = _jugar_completa(seed)
        for semana, ofertas in vistas["B"]:
            if semana in (2, 3):
                cats = [o.carta.categoria for o in ofertas]
                assert "sucia" in cats
                assert "buena" in cats


def test_a_siempre_tiene_alguna_mala_accion_y_respeta_semana_minima():
    for seed in range(30):
        _, vistas = _jugar_completa(seed)
        for j in "AB":
            for semana, ofertas in vistas[j]:
                assert all(o.carta.semana_min <= semana for o in ofertas)
        for _, ofertas in vistas["A"]:
            assert any(o.carta.categoria == "mala" for o in ofertas)


def test_a_veces_en_semana_4_o_mas_B_no_tiene_opcion_limpia():
    sin_limpia = 0
    for seed in range(200):
        p, vistas = _jugar_completa(seed)
        for semana, ofertas in vistas["B"]:
            if semana >= 4 and not any(o.carta.categoria in ("buena", "media") for o in ofertas):
                sin_limpia += 1
    assert sin_limpia > 0


def test_las_cartas_de_siembra_siempre_traen_mentira():
    for seed in range(20):
        p = Partida(seed=seed)
        for o in p.ofertas["A"]:
            if any(e["tipo"] == "sembrar" for e in o.carta.efectos):
                assert o.mentira_id in p.pueblo.mentiras


def test_partida_de_6_semanas_termina_y_da_un_final():
    for estilo in ESTILOS:
        p, _ = _jugar_completa(1, estilo, estilo)
        assert p.terminada and p.estado.semana == 7
        f = p.final()
        assert f["ganador"] in ("A", "B") and len(f["lineas"]) == 3
        assert len(p.registro) == 6


def test_jugar_despues_del_final_da_error():
    p, _ = _jugar_completa(1)
    try:
        p.jugar_semana(0, 0)
        assert False
    except RuntimeError:
        pass


def test_misma_semilla_misma_partida():
    a, _ = _jugar_completa(11, "agresivo", "prudente")
    b, _ = _jugar_completa(11, "agresivo", "prudente")
    assert a.registro == b.registro


def test_el_registro_tiene_el_formato_del_diseno():
    p, _ = _jugar_completa(2)
    r = p.registro[2]
    assert r.startswith("[Semana 3]") and "A eligió:" in r and "B eligió:" in r
    assert "Resolución:" in r and "Estado oculto:" in r
