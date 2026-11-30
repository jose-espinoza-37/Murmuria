import json
import random

from engine.bots import elegir
from engine.partida import Partida

SOLO_A = ["creencia", "sospecha", "favor", "amarillo", "naranja", "rojo", "🟡", "🟠", "🔴", "puntos"]
SOLO_B_PARA_A = ["es_B", "confianza", "dureza", "indicios", "clientela", "yo", "desconfiado", "confiado"]


def _recorrer(seed):
    """Itera (partida, informe_A, informe_B) en cada semana, incluida la apertura."""
    p = Partida(seed=seed)
    rng = random.Random(seed)
    yield p, p.informe_apertura("A"), p.informe_apertura("B")
    while not p.terminada:
        p.jugar_semana(elegir("aleatorio", "A", p.ofertas["A"], rng), elegir("aleatorio", "B", p.ofertas["B"], rng))
        if not p.terminada:
            yield p, p.informe("A"), p.informe("B")


def test_B_nunca_recibe_datos_ocultos_de_A():
    for seed in range(15):
        for p, _, inf_B in _recorrer(seed):
            texto = json.dumps(inf_B.a_dict(), ensure_ascii=False).lower()
            for palabra in SOLO_A:
                assert palabra not in texto, f"B ve '{palabra}' (semana {inf_B.semana})"


def test_A_nunca_recibe_datos_ocultos_de_B_ni_sabe_quien_es_B():
    for seed in range(15):
        for p, inf_A, _ in _recorrer(seed):
            texto = json.dumps(inf_A.a_dict(), ensure_ascii=False).lower()
            for palabra in SOLO_B_PARA_A:
                assert palabra not in texto, f"A ve '{palabra}' (semana {inf_A.semana})"
            for n in inf_A.vista.get("nodos", []):          # los comerciantes se ven todos iguales
                assert set(n) == {"id", "nombre", "grupo", "pos", "puntos"}


def test_apertura_distinta_para_cada_jugador():
    p = Partida(seed=1)
    a, b = p.informe_apertura("A"), p.informe_apertura("B")
    assert a.lineas != b.lineas and a.titulo != b.titulo
    assert p.informe("A").titulo == a.titulo           # antes de jugar, el informe es el de apertura


def test_A_ve_puntos_y_alertas_cuando_sube_un_color():
    hubo_alerta = False
    for seed in range(10):
        for p, inf_A, _ in _recorrer(seed):
            if inf_A.alertas:
                hubo_alerta = True
                assert any(e in a for a in inf_A.alertas for e in ("🟡", "🟠", "🔴"))
    assert hubo_alerta


def test_B_ve_iconos_de_confianza_en_todos_los_nodos():
    p = Partida(seed=1)
    p.jugar_semana(0, 0)
    vista = p.informe("B").vista
    assert vista["yo"] == p.pueblo.id_B
    assert len(vista["nodos"]) == 12
    assert {n["confianza"] for n in vista["nodos"]} <= {"confiado", "neutral", "desconfiado"}


def test_B_siente_los_sintomas_cuando_baja_la_clientela():
    sintomas = 0
    for seed in range(10):
        for p, _, inf_B in _recorrer(seed):
            if any("menos gente" in l for l in inf_B.lineas):
                sintomas += 1
    assert sintomas > 0
