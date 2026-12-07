"""CONTRATO DE RED: todo lo que el servidor envía debe sobrevivir intacto a JSON.
(Un diccionario con claves numéricas pasa a claves de texto al viajar: así se coló el error del minimapa.)"""
import json
import random

import pytest

from engine.bots import BotAzar, BotHeuristico
from engine.partida import Partida
from engine.vistas import msg_final, msg_resultado, msg_ronda, msg_start
from net.protocolo import codificar, Lector, no_nativo_json


def por_cable(msg):
    """Lo que realmente llega al otro lado: codificar -> bytes -> decodificar."""
    return Lector().alimentar(codificar(msg))[0]


def test_detector_de_no_nativos():
    assert no_nativo_json({"a": [1, 2.5, "x", None, True]}) == []
    assert no_nativo_json({1: "a"})                         # clave entera: MAL
    assert no_nativo_json({"v": (1, 2)})                    # tupla: MAL
    assert no_nativo_json({"v": {1, 2}})                    # conjunto: MAL
    assert no_nativo_json({"x": float("nan")})
    # y lo que ocurre de verdad con una clave entera:
    assert json.loads(json.dumps({1: 50})) == {"1": 50}


def _revisar(msg, donde):
    assert no_nativo_json(msg, donde) == [], no_nativo_json(msg, donde)
    assert por_cable(msg) == msg, "el mensaje cambia al pasar por JSON: " + donde


@pytest.mark.parametrize("seed,bots", [(1, "azar"), (2, "heur"), (3, "azar"), (4, "heur"), (5, "azar"), (6, "heur")])
def test_todos_los_mensajes_de_una_partida_sobreviven_a_json(seed, bots):
    cls = BotHeuristico if bots == "heur" else BotAzar
    p = Partida(seed=seed)
    b = {"A": cls(seed), "B": cls(seed + 1)}
    for j in "AB":
        _revisar(msg_start(p, j), "START")
    n = 0
    while p.iniciar_ronda():
        for j in "AB":
            _revisar(msg_ronda(p, j), "RONDA/%s/r%d" % (j, p.mundo.ronda))
            ids = b[j].elegir(p, j, p.ronda.ofertas[j])
            p.elegir(j, ids) if ids else p.pasiva(j)
        for pop in p.ventanas_pendientes():
            p.responder(pop.jugador, b[pop.jugador].responder(p, pop))
        p.resolver()
        for j in "AB":
            _revisar(msg_resultado(p, j), "RESULTADO/%s/r%d" % (j, p.mundo.ronda))
            m = por_cable(msg_resultado(p, j))
            for h in m["vista"]["habitantes"]:               # los ids siguen siendo ENTEROS tras el cable
                assert isinstance(h["id"], int) and all(isinstance(v, int) for v in h["vecinos"])
            assert all(isinstance(e["a"], int) for e in m["vista"]["eventos"])
        n += 1
    for j in "AB":
        _revisar(msg_final(p, j), "FINAL/%s" % j)
    assert n >= 1


def test_muchas_semillas_contrato():
    for s in range(40):
        p = Partida(seed=100 + s)
        bots = {"A": BotAzar(s), "B": BotAzar(s + 1)}
        while p.iniciar_ronda():
            for j in "AB":
                _revisar(msg_ronda(p, j), "RONDA")
                ids = bots[j].elegir(p, j, p.ronda.ofertas[j])
                p.elegir(j, ids) if ids else p.pasiva(j)
            for pop in p.ventanas_pendientes():
                p.responder(pop.jugador, True)
            p.resolver()
            for j in "AB":
                _revisar(msg_resultado(p, j), "RESULTADO")
