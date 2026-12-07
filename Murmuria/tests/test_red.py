"""Pruebas de red (Fase 4): todo por 127.0.0.1 con puerto efímero."""
import copy
import json
import os
import threading
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import pytest

from engine.config import cargar_config
from net.botred import BotRed
from net.cliente import SesionRed
from net.protocolo import Lector, codificar
from net.servidor import Servidor
from ui import escenas as E
from ui.app import App


def esperar(cond, t=20.0, pausa=0.01):
    fin = time.monotonic() + t
    while not cond():
        if time.monotonic() > fin:
            return False
        time.sleep(pausa)
    return True


def cfg_rapida():
    c = cargar_config()
    c["tiempo_eleccion_s"], c["popup_s"] = 0.4, 0.3
    c["red"] = dict(c["red"], gracia_s=0.3, puerto=0)
    return c


def servidor(rol_host="A", seed=1, cfg=None):
    s = Servidor(rol_host, puerto=0, interfaz="127.0.0.1", seed=seed, cfg=cfg or cfg_rapida())
    s.iniciar()
    return s


# ------------------------------------------------------------------ protocolo
def test_lector_mensajes_partidos_y_pegados():
    a, b = {"t": "X", "txt": "ñandú ¿qué?"}, {"t": "Y", "n": 3}
    datos = codificar(a) + codificar(b)
    lec, out = Lector(), []
    for i in range(0, len(datos), 5):                     # llegan en trozos de 5 bytes
        out += lec.alimentar(datos[i:i + 5])
    assert out == [a, b]
    assert Lector().alimentar(codificar(a) + codificar(b)) == [a, b]


def test_parsear_destino():
    from ui.escenas import parsear_destino
    assert parsear_destino("192.168.1.5", 7777) == ("192.168.1.5", 7777)
    assert parsear_destino(" 10.0.0.2:9000 ", 7777) == ("10.0.0.2", 9000)
    for malo in ("", "   ", "1.2.3.4:abc", "1.2.3.4:99999", "a b"):
        with pytest.raises(ValueError):
            parsear_destino(malo, 7777)


# ------------------------------------------------------------------ partidas
@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_partida_completa_entre_dos_clientes(seed):
    srv = servidor("A", seed)
    b1, b2 = BotRed("127.0.0.1", srv.puerto, seed), BotRed("127.0.0.1", srv.puerto, seed + 50)
    assert esperar(srv.terminado.is_set, 30), "la partida no terminó"
    assert srv.error is None and b1.s.error is None and b2.s.error is None
    assert {b1.s.rol, b2.s.rol} == {"A", "B"}
    f1, f2 = b1.s.final(), b2.s.final()
    assert f1["resultado"] == f2["resultado"] == srv.p.final["resultado"]
    assert f1["dinero_A"] == f2["dinero_A"] == srv.p.final["dinero_A"]
    assert f1["gana"] != "yo" or f2["gana"] != "yo"        # no ganan los dos


def test_cada_jugador_recibe_solo_su_vista():
    srv = servidor("B", 7)
    b1, b2 = BotRed("127.0.0.1", srv.puerto, 1), BotRed("127.0.0.1", srv.puerto, 2)
    assert esperar(srv.terminado.is_set, 30)
    for s in (b1.s, b2.s):
        letra = s.rol
        for m in s.mensajes:
            txt = json.dumps(m, ensure_ascii=False)
            if m["t"] == "RONDA":
                assert all(o["id"].startswith(letra) for o in m["ofertas"])        # solo SUS cartas
                assert all("efectos" not in o["carta"] for o in m["ofertas"])      # sin reglas internas
            if m["t"] == "RESULTADO" and letra == "B":
                assert m["vista"]["vista"] == "confianza" and all(h["vecinos"] == [] for h in m["vista"]["habitantes"])
                assert all(e["tipo"] == "ajuste" for e in m["vista"]["eventos"])
            if letra == "B":
                for tabu in ("habitantes_por_nivel", "L_mentira", "D_A", '"mentiras"'):
                    assert tabu not in txt, (tabu, m["t"])


def test_servidor_arrancado_en_rol_pedido():
    for host_rol in ("A", "B"):
        srv = servidor(host_rol, 3)
        host = SesionRed("127.0.0.1", srv.puerto, es_host=True)
        assert esperar(lambda: host.estado == "esperando_rival")
        otro = BotRed("127.0.0.1", srv.puerto, 1)
        assert esperar(lambda: host.iniciado and otro.s.iniciado)
        assert host.rol == host_rol and otro.s.rol == ("B" if host_rol == "A" else "A")
        host.cerrar(); otro.cerrar(); srv.detener()


def test_sin_respuesta_es_pasiva_y_la_partida_sigue():
    srv = servidor("A", 9)
    bot = BotRed("127.0.0.1", srv.puerto, 1)
    mudo = SesionRed("127.0.0.1", srv.puerto)

    def jugar_mudo():                                  # lee el informe y NUNCA elige ni responde popups
        while not mudo.error:
            r = mudo.iniciar_ronda()
            if r == "fin":
                return
            if r == "ok":
                mudo.listo()
                esperar(lambda: mudo.estado_post() == "resultado" or mudo.error, 10)
            else:
                time.sleep(0.01)
    threading.Thread(target=jugar_mudo, daemon=True).start()
    assert esperar(srv.terminado.is_set, 40)
    assert srv.error is None
    assert mudo.final() is not None
    log = srv.p.log.texto()
    assert "acción pasiva" in log


def test_eleccion_invalida_se_trata_como_pasiva():
    srv = servidor("A", 11)
    bot = BotRed("127.0.0.1", srv.puerto, 1)
    tramposo = SesionRed("127.0.0.1", srv.puerto)

    def jugar():
        while not tramposo.error:
            r = tramposo.iniciar_ronda()
            if r == "fin":
                return
            if r == "ok":
                tramposo.listo()
                esperar(tramposo.puede_elegir, 5)
                tramposo.elegir(["CARTA_QUE_NO_EXISTE", "OTRA"])
                esperar(lambda: tramposo.estado_post() == "resultado" or tramposo.error, 10)
            else:
                time.sleep(0.01)
    threading.Thread(target=jugar, daemon=True).start()
    assert esperar(srv.terminado.is_set, 40)
    assert srv.error is None and tramposo.final() is not None


def test_rival_se_desconecta():
    srv = servidor("A", 13)
    a = SesionRed("127.0.0.1", srv.puerto)
    b = SesionRed("127.0.0.1", srv.puerto)
    assert esperar(lambda: a.iniciado and b.iniciado)
    assert esperar(lambda: a.iniciar_ronda() == "ok")
    b.cerrar()
    assert esperar(lambda: a.error is not None, 10)
    assert "desconect" in a.error.lower()
    assert esperar(srv.terminado.is_set, 10)


def test_tercer_jugador_recibe_lleno():
    srv = servidor("A", 14)
    a, b = SesionRed("127.0.0.1", srv.puerto), SesionRed("127.0.0.1", srv.puerto)
    assert esperar(lambda: a.iniciado and b.iniciado)
    c = SesionRed("127.0.0.1", srv.puerto)
    assert esperar(lambda: c.error is not None, 5)
    assert "dos jugadores" in c.error


def test_conexion_rechazada_da_error_claro():
    s = SesionRed("127.0.0.1", 1, timeout=1.0)            # puerto 1: nadie escucha
    assert esperar(lambda: s.error is not None, 5)
    assert "No se pudo conectar" in s.error


# ------------------------------------------------------------------ interfaz sobre la red
def avanzar_ui(app, hasta, limite=60.0, dt=0.05, accion=None):
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        if hasta():
            return True
        if accion:
            accion()
        app.paso(dt)
        time.sleep(0.002)
    return False


def conductor(app):
    """Lo que haría una persona: pasar informe, elegir la primera carta asequible, responder popups."""
    esc = app.escena
    if isinstance(esc, E.Informe):
        app.paso(0.01, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
    elif isinstance(esc, E.Eleccion) and esc.t > 1.0 and not esc.listo:
        ok = [i for i in range(len(esc.ofs)) if esc.asequible(i)]
        if ok:
            esc.alternar(ok[0]); esc.confirmar()
        else:
            esc.pasar()
    elif isinstance(esc, E.Popup):
        esc._resp(True)
    elif isinstance(esc, E.Minimapa):
        esc.saltar()
        if esc.fin:
            esc.siguiente()


@pytest.mark.parametrize("rol_host", ["A", "B"])
def test_interfaz_anfitrion_completa_una_partida_en_red(rol_host):
    cfg = cfg_rapida(); cfg["tiempo_eleccion_s"] = 15
    app = App(headless=True, seed=21, cfg=cfg); app.dibujar_activo = False
    app.crear_red(rol_host)
    app.paso(0.05); app.paso(0.6)
    assert isinstance(app.escena, E.Sala) and app.escena.ips and app.escena.puerto
    bot = BotRed("127.0.0.1", app.servidor.puerto, 5)
    assert avanzar_ui(app, lambda: isinstance(app.escena, E.Final), 60, accion=lambda: conductor(app))
    assert app.sesion.rol == rol_host and app.escena.f["rondas"] >= 1
    app.dibujar_activo = True
    app.paso(0.05)                                    # la pantalla final se dibuja
    app.cerrar_red(); bot.cerrar()


def test_interfaz_invitado_se_une_y_juega():
    srv = servidor("B", 22)
    bot = BotRed("127.0.0.1", srv.puerto, 3)
    assert esperar(lambda: len(srv.conns) == 1)
    app = App(headless=True, seed=22, cfg=cfg_rapida()); app.dibujar_activo = False
    app.unirse_red("127.0.0.1", srv.puerto)
    assert avanzar_ui(app, lambda: isinstance(app.escena, E.Final), 60, accion=lambda: conductor(app))
    assert app.sesion.rol == "A"                      # el anfitrión (bot) eligió B
    app.cerrar_red(); bot.cerrar()


def test_interfaz_muestra_error_si_el_rival_se_va():
    cfg = cfg_rapida()
    app = App(headless=True, seed=23, cfg=cfg); app.dibujar_activo = False
    app.crear_red("A")
    bot = BotRed("127.0.0.1", app.servidor.puerto, 2)
    assert avanzar_ui(app, lambda: isinstance(app.escena, E.Informe), 20)
    bot.cerrar()
    assert avanzar_ui(app, lambda: isinstance(app.escena, E.ErrorRed), 20)
    assert "desconect" in app.escena.msg.lower()
    app.dibujar_activo = True; app.paso(0.05)
    app.escena.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    app.paso(0.05); app.paso(0.7)
    assert isinstance(app.escena, E.Menu) and app.sesion is None


def test_error_de_ip_mala_en_la_interfaz():
    app = App(headless=True, cfg=cfg_rapida()); app.dibujar_activo = False
    app.escena = E.UnirseIP(app); app.escena.txt = "999.999.1"
    app.escena.conectar()
    assert avanzar_ui(app, lambda: isinstance(app.escena, E.ErrorRed), 20)


def test_las_pruebas_no_escriben_en_el_disco_del_usuario():
    from pathlib import Path
    app = App(headless=True, cfg=cfg_rapida())
    app.guardar_ip("1.2.3.4")
    assert not (Path.home() / ".murmuria_ip").exists() and app._leer_ip() == ""


def test_interfaz_en_red_con_dibujo_encendido_renderiza_el_minimapa():
    """Regresión del error 'str - int' en pos_hab: el minimapa llega por JSON y se DIBUJA."""
    cfg = cfg_rapida(); cfg["tiempo_eleccion_s"] = 15
    for rol in ("A", "B"):
        app = App(headless=True, seed=31, cfg=cfg)              # dibujar_activo = True
        app.crear_red(rol)
        bot = BotRed("127.0.0.1", app.servidor.puerto, 9)
        vistos = {"mm": 0}

        def accion():
            if isinstance(app.escena, E.Minimapa):
                vistos["mm"] += 1
            conductor(app)
        assert avanzar_ui(app, lambda: isinstance(app.escena, E.Final), 90, accion=accion)
        assert vistos["mm"] >= 3                                  # se dibujó el minimapa varias veces
        assert app.sesion.error is None
        app.cerrar_red(); bot.cerrar()
