"""Pruebas de la interfaz SIN ventana (SDL en modo 'dummy')."""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import pytest
from ui.app import App
from ui import escenas as E
from ui.sesion import SesionLocal
from engine.modelos import Oferta


def nueva(app, rol):
    app.nueva_partida(rol)
    avanzar(app, 0.8)                                   # termina la transición a Informe


def avanzar(app, seg, dt=0.05):
    for _ in range(int(seg / dt)):
        app.paso(dt)


def tecla(app, k):
    app.paso(0.01, [pygame.event.Event(pygame.KEYDOWN, key=k)])


def jugar_hasta_final(app, rol, estrategia="primera"):
    n = 0
    while not isinstance(app.escena, E.Final) and n < 400:
        n += 1
        esc = app.escena
        if isinstance(esc, E.Informe):
            tecla(app, pygame.K_RETURN)
        elif isinstance(esc, E.Eleccion):
            avanzar(app, 1.0)
            ok = [i for i in range(len(esc.ofs)) if esc.asequible(i)]
            if ok and estrategia == "primera":
                esc.alternar(ok[-1]); esc.confirmar()
            elif estrategia == "pasar":
                esc.pasar()
        elif isinstance(esc, E.Popup):
            esc._resp(True)
        elif isinstance(esc, E.Minimapa):
            esc.saltar(); avanzar(app, 0.2); esc.siguiente()
        avanzar(app, 0.7)
    return n


@pytest.mark.parametrize("rol,seed", [("A", 1), ("B", 2), ("A", 3), ("B", 4), ("A", 5), ("B", 6)])
def test_partida_completa_por_la_ui(rol, seed):
    app = App(bot="heur", seed=seed, headless=True); app.dibujar_activo = False
    avanzar(app, 0.3)
    nueva(app, rol)
    jugar_hasta_final(app, rol)
    assert isinstance(app.escena, E.Final)
    app.dibujar_activo = True
    avanzar(app, 0.5)                                  # dibuja el final sin errores
    assert app.sesion.terminada and app.escena.f["rondas"] >= 1


def test_siempre_pasar_tambien_termina():
    app = App(bot="azar", seed=7, headless=True); app.dibujar_activo = False
    nueva(app, "B")
    jugar_hasta_final(app, "B", "pasar")
    assert isinstance(app.escena, E.Final)


def test_tiempo_agotado_es_pasiva():
    app = App(bot="azar", seed=8, headless=True); app.dibujar_activo = False
    nueva(app, "A")
    tecla(app, pygame.K_RETURN); avanzar(app, 0.8)
    assert isinstance(app.escena, E.Eleccion)
    avanzar(app, app.sesion.tiempo_eleccion + 2.5)
    assert app.sesion.p.ronda.elecciones["A"] == []
    assert isinstance(app.escena, (E.Espera, E.Popup, E.Minimapa))


def test_popup_sin_respuesta_no_paga():
    app = App(bot="azar", seed=9, headless=True); app.dibujar_activo = False
    nueva(app, "B")
    app.sesion.pasiva()
    pop = E.Popup(app, {"texto": "El inspector te exige 45. ¿Pagas?", "monto": 45, "puede": True})
    app.escena = pop
    avanzar(app, app.sesion.tiempo_popup + 1.0)
    assert app.sesion.p.ronda.respuestas["B"] is False


def test_reglas_de_seleccion_de_cartas():
    app = App(bot="azar", seed=10, headless=True); app.dibujar_activo = False
    nueva(app, "B")
    cartas = app.sesion.p.cartas["B"]
    esc = E.Eleccion(app)
    esc.ofs = [Oferta(cartas[0], 30), Oferta(cartas[1], 30), Oferta(cartas[2], 90), Oferta(cartas[11], 40)]  # 3 normales + B12
    esc.caja = 100
    esc.alternar(0); assert esc.sel == [0]
    esc.alternar(1); assert esc.sel == [1]              # cambiar de carta normal
    esc.alternar(3); assert sorted(esc.sel) == [1, 3]   # normal + especial (30+40 <= 100)
    esc.alternar(0); assert sorted(esc.sel) == [0, 3]   # sustituye la normal, conserva la especial
    esc.alternar(2); assert esc.sel == [2]              # 90 no cabe con la especial: queda sola
    esc.caja = 80
    esc.alternar(2); assert esc.sel == [2] or esc.sel == []   # 90 > 80: no es elegible
    esc.sel = []
    esc.alternar(2); assert esc.sel == []               # inasequible: se ignora
    esc.alternar(3); esc.alternar(3); assert esc.sel == []    # alternar quita


@pytest.mark.parametrize("rol", ["A", "B"])
def test_minimapa_termina_en_el_valor_del_motor(rol):
    app = App(bot="heur", seed=11, headless=True); app.dibujar_activo = False
    nueva(app, rol)
    tecla(app, pygame.K_RETURN); avanzar(app, 1.0)
    esc = app.escena
    ok = [i for i in range(len(esc.ofs)) if esc.asequible(i)]
    esc.alternar(ok[0]); esc.confirmar(); avanzar(app, 2.0)
    mm = app.escena
    while not isinstance(mm, E.Minimapa):
        avanzar(app, 0.5); mm = app.escena
    for hid in mm.V1:
        assert isinstance(hid, int)
        assert abs(mm.valor(hid, mm.t_fin) - mm.V1[hid]) < 1e-6
    avanzar(app, 12)
    assert mm.fin and mm.btn.activo


def test_b_nunca_ve_hilos_en_su_minimapa():
    app = App(bot="heur", seed=12, headless=True); app.dibujar_activo = False
    nueva(app, "B")
    while not isinstance(app.escena, E.Final):
        esc = app.escena
        if isinstance(esc, E.Informe): tecla(app, pygame.K_RETURN)
        elif isinstance(esc, E.Eleccion):
            avanzar(app, 1.0); esc.pasar()
        elif isinstance(esc, E.Popup): esc._resp(False)
        elif isinstance(esc, E.Minimapa):
            assert esc.v["vista"] == "confianza" and all(h["vecinos"] == [] for h in esc.v["habitantes"])
            assert all(e["tipo"] == "ajuste" for e in esc.v["eventos"])
            esc.saltar(); avanzar(app, 0.2); esc.siguiente()
        avanzar(app, 0.7)


def test_transicion_pasar_pagina_dibuja():
    app = App(bot="azar", seed=13, headless=True)
    app.nueva_partida("A")
    for _ in range(5):
        app.paso(0.05)
        assert app.pantalla.get_size() == (1280, 720)
    assert app.trans is not None


def test_ui_solo_usa_la_sesion():
    """La UI no debe importar el motor de reglas (solo la Sesion lo hace)."""
    import pathlib, re
    for f in pathlib.Path(__file__).resolve().parents[1].glob("src/ui/*.py"):
        if f.name == "sesion.py":
            continue
        assert not re.search(r"from engine\.partida|import engine\.partida|Partida\(", f.read_text()), f.name
