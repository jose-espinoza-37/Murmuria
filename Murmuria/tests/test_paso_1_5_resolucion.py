import copy
import random

from engine.cartas import CartaOfrecida, cargar_cartas
from engine.config import cargar_config
from engine.modelos import crear_estado, crear_pueblo
from engine.partida import Partida
from engine.resolucion import resolver_semana


def _of(jugador, carta_id, mentira=None):
    cartas, _ = cargar_cartas(jugador)
    return CartaOfrecida(next(c for c in cartas if c.id == carta_id), mentira)


def _fotografia(pueblo, estado):
    return ({i: dict(n.creencia) for i, n in pueblo.nodos.items()},
            {i: (n.confianza_A, n.confianza_B, n.sospecha_A) for i, n in pueblo.nodos.items()},
            (estado.dinero_A, estado.dinero_B, estado.clientela_B, estado.dureza_B))


def test_el_orden_de_A_y_B_no_cambia_el_resultado():
    cfg = cargar_config()
    resultados = []
    for invertir in (False, True):
        pueblo, estado = crear_pueblo(random.Random(7)), crear_estado(cfg)
        resolver_semana(pueblo, estado, cfg, _of("A", "A_susurrar_chismosa", "robo"),
                        _of("B", "B_desmentir"), invertir_orden=invertir)
        resultados.append(_fotografia(pueblo, estado))
    a, b = resultados
    assert a[0] == b[0] and a[1] == b[1]
    assert all(abs(x - y) < 1e-9 for x, y in zip(a[2], b[2]))


def test_sin_elegir_se_aplica_la_accion_pasiva():
    p = Partida(seed=3)
    caja_A, caja_B = p.estado.dinero_A, p.estado.dinero_B
    res = p.jugar_semana(None, None)
    assert res.carta_A == "Atender el negocio" and res.carta_B == "Atender el puesto"
    assert p.estado.dinero_A > caja_A and p.estado.dinero_B > caja_B


def test_pasar_semana_avanza_el_contador():
    p = Partida(seed=3)
    assert p.estado.semana == 1
    p.jugar_semana(0, 0)
    assert p.estado.semana == 2


def test_desmentir_baja_creencia_y_confianza_en_A():
    cfg = cargar_config()
    pueblo, estado = crear_pueblo(random.Random(1)), crear_estado(cfg)
    pueblo.nodos["plaza"].creencia["robo"] = 50
    antes = pueblo.nodos["plaza"].confianza_A
    resolver_semana(pueblo, estado, cfg, _of("A", "A_invitar_boticario"), _of("B", "B_desmentir"))
    assert pueblo.nodos["plaza"].valor("robo") < 50
    assert pueblo.nodos["plaza"].confianza_A == antes - 4


def test_confianza_y_sospecha_se_mantienen_entre_0_y_100():
    cfg = cargar_config()
    pueblo, estado = crear_pueblo(random.Random(1)), crear_estado(cfg)
    pueblo.nodos["plaza"].confianza_A = 2
    resolver_semana(pueblo, estado, cfg, _of("A", "A_invitar_boticario"), _of("B", "B_desmentir"))
    assert pueblo.nodos["plaza"].confianza_A == 0
