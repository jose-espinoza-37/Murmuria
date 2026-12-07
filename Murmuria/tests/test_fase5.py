"""Fase 5: contenido (textos variados, ayuda) y balance."""
import importlib.util
import os
import pathlib
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import pytest

from engine.bots import BotAzar, BotExperto, BotPasivo
from engine.config import cargar_datos
from engine.informes import texto_final
from engine.partida import Partida
from engine.vistas import consejos_de
from ui import escenas as E
from ui.app import App

RAIZ = pathlib.Path(__file__).resolve().parents[1]


def cargar_balance():
    spec = importlib.util.spec_from_file_location("balance", RAIZ / "tools" / "balance.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ textos
def test_textos_completos_y_variados():
    t = cargar_datos("textos/textos.json")
    for rol in "AB":
        for banda in ("bajo", "medio", "alto"):
            assert len(t["estado"][rol][banda]) >= 3, (rol, banda)
    for k in ("frio", "normal"):
        assert len(t["sintomas_B"][k]) >= 2
    for k in ("victoria", "victoria_quiebra", "derrota", "empate", "empate_quiebra", "quiebra"):
        assert len(t["finales"][k]) >= 1, k
    assert len(t["consejos"]) >= 8 and t["consejos_A"] and t["consejos_B"]
    m = cargar_datos("mentiras.json")
    for k, v in m.items():
        for nivel in ("amarillo", "naranja", "rojo"):
            assert isinstance(v[nivel], list) and len(v[nivel]) >= 2, (k, nivel)


def test_los_avisos_clave_conservan_sus_palabras_en_todas_las_variantes():
    t = cargar_datos("textos/textos.json")["avisos"]
    assert all("Don Aurelio" in x for x in t["delacion"])
    assert all("esposa" in x for x in t["iselda_B"])
    assert all("{nombre}" in x for x in t["quiebra_npc"])


def test_variar_textos_no_toca_el_azar_del_juego():
    p = Partida(seed=5); p.iniciar_ronda()
    est = p.rng.getstate()
    for _ in range(5):
        p.informes(); p.aviso("delacion"); p.variante("x", ["a", "b", "c"])
    assert p.rng.getstate() == est


def test_variante_es_determinista_y_cambia_con_la_ronda():
    p = Partida(seed=9); p.mundo.ronda = 1
    ops = ["a", "b", "c", "d", "e"]
    assert p.variante("k", ops) == p.variante("k", ops)
    vistos = set()
    for r in range(1, 30):
        p.mundo.ronda = r
        vistos.add(p.variante("k", ops))
    assert len(vistos) >= 3                                    # no se queda siempre en la misma


def test_aviso_formatea_nombre():
    p = Partida(seed=1); p.mundo.ronda = 2
    assert "Gaspar" in p.aviso("quiebra_npc", nombre="Gaspar")


def _final(motivo, res):
    p = Partida(seed=2); p.mundo.ronda = 6
    p.final = {"resultado": res, "motivo": motivo, "dinero_A": 500, "dinero_B": 300, "S": 0, "E": 0, "R": 0,
               "L_media": 50, "rondas_jugadas": 6}
    return p


def test_textos_de_final_segun_motivo():
    t = cargar_datos("textos/textos.json")["finales"]
    p = _final("quiebra_B", "A")
    a, b = texto_final(p, "A"), texto_final(p, "B")
    assert a["titulo"] == "victoria" and a["texto"] in t["victoria_quiebra"]
    assert b["titulo"] == "quiebra" and b["texto"] in t["quiebra"]
    p = _final("quiebra_A", "B")
    assert texto_final(p, "A")["titulo"] == "quiebra" and texto_final(p, "B")["titulo"] == "victoria"
    p = _final("quiebran_ambos", "empate")
    assert texto_final(p, "A")["texto"] in t["empate_quiebra"]
    p = _final("puntuacion", "B")
    assert texto_final(p, "B")["texto"] in t["victoria"] and texto_final(p, "A")["texto"] in t["derrota"]


def test_consejos_por_rol():
    p = Partida(seed=1)
    assert set(consejos_de(p, "A")) >= set(p.textos["consejos_A"]) and not set(p.textos["consejos_B"]) & set(consejos_de(p, "A"))


# ------------------------------------------------------------------ ayuda
def test_ayuda_navega_y_se_dibuja():
    app = App(headless=True)
    app.escena = E.Ayuda(app, lambda: E.Menu(app))
    n = len(app.escena.pags)
    assert n >= 4
    for i in range(n):
        app.escena.i = i
        app.paso(0.05)
    app.escena.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
    assert app.escena.i == n - 1                                # no se pasa del final
    app.escena.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    app.paso(0.05); app.paso(0.7)
    assert isinstance(app.escena, E.Menu)


def test_ayuda_en_partida_solo_muestra_tu_papel():
    for rol, otro in (("A", "B"), ("B", "A")):
        app = App(headless=True, seed=1); app.dibujar_activo = False
        app.nueva_partida(rol); app.paso(0.05); app.paso(0.8)
        assert isinstance(app.escena, E.Informe)
        app.paso(0.01, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1)])
        app.paso(0.05); app.paso(0.8)
        assert isinstance(app.escena, E.Ayuda)
        roles = {p["rol"] for p in app.escena.pags}
        assert rol in roles and otro not in roles
        app.escena.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        app.paso(0.05); app.paso(0.8)
        assert isinstance(app.escena, E.Informe)


# ------------------------------------------------------------------ bots y balance
def test_bot_pasivo_nunca_juega():
    p = Partida(seed=3)
    p.jugar({"A": BotPasivo(), "B": BotPasivo()})
    assert p.jugadas == [] and p.terminada


def test_bots_expertos_terminan_siempre_y_registran_jugadas():
    for s in range(60):
        p = Partida(seed=s)
        f = p.jugar({"A": BotExperto(s), "B": BotExperto(s + 1)})
        assert f["resultado"] in ("A", "B", "empate") and p.jugadas


def test_herramienta_de_balance_funciona():
    b = cargar_balance()
    cfg = __import__("engine.config", fromlist=["x"]).cargar_config()
    r = b.resumen(cfg, "exp", "exp", 6)
    assert abs(r["A"] + r["B"] + r["E"] - 100) < 1e-6
    cartas = {}
    b.resumen(cfg, "exp", "exp", 6, cartas=cartas)
    assert cartas and all(v[0] >= v[1] for v in cartas.values())
    c2 = dict(cfg, pesos=dict(cfg["pesos"]))
    b.poner(c2, "pesos.B_L", "0.4")
    assert c2["pesos"]["B_L"] == 0.4 and cfg["pesos"]["B_L"] != 0.4


def test_barrera_de_balance():
    """Si un cambio rompe el equilibrio grosero, esta prueba avisa (no exige 50/50 exacto)."""
    b = cargar_balance()
    cfg = __import__("engine.config", fromlist=["x"]).cargar_config()
    n = 200
    ee = b.resumen(cfg, "exp", "exp", n, seed0=5000)
    assert 25 <= ee["A"] <= 60 and 30 <= ee["B"] <= 65, ee                  # competentes: parejo
    assert b.resumen(cfg, "pasivo", "exp", 80, seed0=7000)["A"] < 10          # A sin mentir pierde
    assert b.resumen(cfg, "exp", "pasivo", 80, seed0=8000)["A"] > 55          # B sin hacer nada pierde
