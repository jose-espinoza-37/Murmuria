"""Sistema visual: rig de recortes, expresiones, animaciones, efectos, recursos tolerantes y marcador."""
import json
import os
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import pytest

from engine.config import cargar_config
from engine.partida import Partida
from visual import reacciones
from visual.animacion import Animador
from visual.efectos import Efecto
from visual.personaje import Personaje, PersonajeReserva, validar_rig
from visual.recursos import RecursosVisuales

ESTADOS = ["neutral", "feliz", "molesto", "asustado", "malvado", "triste", "confiado"]


@pytest.fixture(scope="module")
def rec():
    pygame.init(); pygame.display.set_mode((8, 8))
    return RecursosVisuales()


def asentar(p, seg=1.5, dt=1 / 30):
    for _ in range(int(seg / dt)):
        p.actualizar(dt)


def pose_de(p):
    pose, var = p.anim.pose_y_variantes()
    return pose, var


# ------------------------------------------------------------------ arte y rigs válidos
@pytest.mark.parametrize("pid", ["jugador_a", "jugador_b"])
def test_los_rigs_son_validos(rec, pid):
    d = json.loads((rec.assets / "personajes" / pid / "rig.json").read_text(encoding="utf-8"))
    assert validar_rig(rec, rec.assets / "personajes" / pid, d) == []
    p = rec.personaje(pid)
    assert isinstance(p, Personaje) and not rec.faltantes


@pytest.mark.parametrize("pid", ["jugador_a", "jugador_b"])
def test_estados_y_acciones_pedidos_existen(rec, pid):
    p = rec.personaje(pid)
    assert set(ESTADOS) <= set(p.estados)
    assert {"saludar", "hablar", "celebrar"} <= set(p.acciones)
    for part in ("cabeza", "torso", "brazo_izq", "brazo_der", "pierna_izq", "pierna_der", "ojos", "cejas", "boca", "sombrero"):
        assert part in p.rig.partes, part


@pytest.mark.parametrize("pid", ["jugador_a", "jugador_b"])
@pytest.mark.parametrize("est", ESTADOS)
def test_cada_expresion_se_dibuja(rec, pid, est):
    p = rec.personaje(pid); p.poner_estado(est); asentar(p)
    s = pygame.Surface((500, 500), pygame.SRCALPHA)
    p.dibujar(s, (250, 470), 0.8)
    r = s.get_bounding_rect()
    assert r.w > 80 and r.h > 200 and r.bottom < 500 and r.top > 0


# ------------------------------------------------------------------ lo que pediste de cada expresión
def test_feliz_levanta_los_brazos_y_salta(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("feliz"); asentar(p, 1.0)
    pose, var = pose_de(p)
    assert pose["brazo_izq"].rot > 100 and pose["brazo_der"].rot < -100
    alturas = []
    for _ in range(60):                                       # un par de saltos
        p.actualizar(1 / 30); alturas.append(pose_de(p)[0]["_raiz"].dy)
    assert min(alturas) < -15 and max(alturas) > -3          # sube y vuelve a bajar


def test_molesto_cruza_brazos_y_golpea_el_suelo_con_un_pie(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("molesto"); asentar(p, 1.0)
    pose, var = pose_de(p)
    assert pose["brazo_izq"].rot < -60 and pose["brazo_der"].rot > 60
    pies = []
    for _ in range(60):
        p.actualizar(1 / 30); pies.append(pose_de(p)[0]["pierna_der"].rot)
    assert min(pies) < -8 and max(pies) > -2                 # el pie sube y baja (golpea)
    assert var["cejas"] == "enojadas"


def test_asustado_retrocede_y_abre_mucho_los_ojos(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("asustado"); asentar(p, 1.0)
    pose, var = pose_de(p)
    assert pose["_raiz"].dx < -8 and pose["torso"].rot < -3
    assert var["ojos"] == "muy_abiertos" and var["boca"] == "miedo"


def test_malvado_inclina_la_cabeza_atras_y_mueve_hombros(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("malvado"); asentar(p, 1.0)
    pose, var = pose_de(p)
    assert pose["cabeza"].rot < -5 and var["boca"] == "malvada"
    ys = []
    for _ in range(45):
        p.actualizar(1 / 30); ys.append(pose_de(p)[0]["brazo_izq"].dy)
    assert max(ys) - min(ys) > 4                              # los hombros (brazos) suben y bajan


def test_triste_baja_cabeza_y_hombros(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("triste"); asentar(p, 1.5)
    pose, var = pose_de(p)
    assert pose["cabeza"].dy > 8 and pose["brazo_izq"].dy > 4 and pose["brazo_der"].dy > 4
    assert var["ojos"] == "tristes"


def test_confiado_cruza_brazos_y_levanta_la_barbilla(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("confiado"); asentar(p, 1.0)
    pose, var = pose_de(p)
    assert pose["brazo_izq"].rot < -60 and pose["brazo_der"].rot > 60
    assert pose["cabeza"].rot < -2 and pose["cabeza"].dy < 0


def test_el_cuerpo_se_queda_y_se_mueven_las_otras_piezas(rec):
    """El torso no se desplaza en ninguna expresión (salvo el salto y el retroceso, que mueven todo el rig)."""
    base = rec.personaje("jugador_a"); asentar(base)
    x0, y0 = base.rig.calcular(pose_de(base)[0])["torso"][:2]
    for est in ("molesto", "triste", "confiado", "malvado"):
        p = rec.personaje("jugador_a"); p.poner_estado(est); asentar(p, 1.5)
        x, y = p.rig.calcular(pose_de(p)[0])["torso"][:2]
        assert abs(x - x0) < 2 and abs(y - y0) < 2, est


def test_los_dos_personajes_comparten_las_mismas_animaciones(rec):
    a, b = rec.personaje("jugador_a"), rec.personaje("jugador_b")
    assert set(a.estados) == set(b.estados) and set(a.acciones) == set(b.acciones)
    assert "cola" not in b.rig.partes                          # B no tiene cola: se ignora sin error
    b.poner_estado("feliz"); asentar(b)                        # el clip menciona 'cola' y no rompe


# ------------------------------------------------------------------ capas: parpadeo, habla, acciones, transiciones
def test_parpadea_en_neutral_pero_no_asustado(rec):
    p = rec.personaje("jugador_a", semilla=3)
    vistos = set()
    for _ in range(600):
        p.actualizar(1 / 30); vistos.add(pose_de(p)[1]["ojos"])
    assert "cerrados" in vistos and "abiertos" in vistos
    q = rec.personaje("jugador_a", semilla=3); q.poner_estado("asustado")
    vistos = set()
    for _ in range(600):
        q.actualizar(1 / 30); vistos.add(pose_de(q)[1]["ojos"])
    assert vistos == {"muy_abiertos"}


def test_hablar_mueve_la_boca(rec):
    p = rec.personaje("jugador_a"); p.hablar(True)
    bocas = set()
    for _ in range(30):
        p.actualizar(1 / 30); bocas.add(pose_de(p)[1]["boca"])
    assert {"habla", "neutra"} <= bocas
    p.hablar(False); p.actualizar(0.1)
    assert pose_de(p)[1]["boca"] == "neutra"


def test_accion_saludar_y_vuelve_a_su_sitio(rec):
    p = rec.personaje("jugador_a"); asentar(p)
    assert p.accion("saludar")
    maximo = 0
    for _ in range(40):
        p.actualizar(1 / 30); maximo = max(maximo, abs(pose_de(p)[0]["brazo_der"].rot))
    assert maximo > 90
    asentar(p, 1.0)
    assert abs(pose_de(p)[0]["brazo_der"].rot) < 6
    assert not p.accion("no_existe")


def test_estado_temporal_regresa_al_anterior(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("confiado")
    p.poner_estado("asustado", 1.0)
    assert p.estado == "asustado"
    asentar(p, 1.3)
    assert p.estado == "confiado"
    assert not p.poner_estado("inventado")


def test_las_transiciones_son_suaves(rec):
    p = rec.personaje("jugador_a"); asentar(p)
    previo = pose_de(p)[0]["brazo_izq"].rot
    p.poner_estado("feliz")
    maximo = 0
    for _ in range(40):
        p.actualizar(1 / 60); r = pose_de(p)[0]["brazo_izq"].rot
        maximo = max(maximo, abs(r - previo)); previo = r
    assert maximo < 25                                          # nada de saltos bruscos de un fotograma a otro


def test_animacion_determinista_con_la_misma_semilla(rec):
    def correr():
        p = rec.personaje("jugador_a", semilla=5); p.poner_estado("malvado"); p.hablar(True)
        out = []
        for _ in range(120):
            p.actualizar(1 / 60)
            pose, var = pose_de(p)
            out.append((round(pose["cabeza"].rot, 4), var["boca"], var["ojos"]))
        return out
    assert correr() == correr()


def test_voltear_refleja_el_personaje(rec):
    p = rec.personaje("jugador_a"); p.poner_estado("asustado"); asentar(p, 1.0)
    a, b = pygame.Surface((600, 500), pygame.SRCALPHA), pygame.Surface((600, 500), pygame.SRCALPHA)
    p.dibujar(a, (300, 470), 0.8, flip=False, sombra=False)
    p.dibujar(b, (300, 470), 0.8, flip=True, sombra=False)
    ra, rb = a.get_bounding_rect(), b.get_bounding_rect()
    assert (ra.centerx - 300) * (rb.centerx - 300) < 0          # retrocede hacia lados opuestos


def test_icono_de_cabeza(rec):
    p = rec.personaje("jugador_a")
    ic = p.icono(40)
    assert 20 < ic.get_width() < 200 and ic.get_height() > 10


# ------------------------------------------------------------------ recursos tolerantes (nunca rompen el juego)
def test_si_falta_el_personaje_usa_uno_de_reserva(tmp_path):
    pygame.init(); pygame.display.set_mode((8, 8))
    r = RecursosVisuales(assets=tmp_path)
    p = r.personaje("jugador_a")
    assert isinstance(p, PersonajeReserva) and r.faltantes
    p.poner_estado("feliz"); p.accion("saludar"); p.hablar(True); p.actualizar(0.1)
    s = pygame.Surface((300, 300), pygame.SRCALPHA)
    p.dibujar(s, (150, 280), 0.5); p.icono(30)


def test_rig_roto_o_con_recorte_fuera_del_atlas_no_tumba_el_juego(tmp_path):
    pygame.init(); pygame.display.set_mode((8, 8))
    carpeta = tmp_path / "personajes" / "jugador_a"
    carpeta.mkdir(parents=True)
    pygame.image.save(pygame.Surface((50, 50), pygame.SRCALPHA), str(carpeta / "atlas.png"))
    (carpeta / "rig.json").write_text(json.dumps({"id": "x", "partes": [
        {"id": "torso", "pos": [0, 0], "pivote": [5, 5], "imagenes": {"n": {"atlas": "atlas.png", "rect": [0, 0, 500, 500]}}}]}))
    r = RecursosVisuales(assets=tmp_path)
    assert isinstance(r.personaje("jugador_a"), PersonajeReserva)
    (carpeta / "rig.json").write_text("{esto no es json")
    r2 = RecursosVisuales(assets=tmp_path)
    assert isinstance(r2.personaje("jugador_a"), PersonajeReserva) and r2.faltantes


def test_tu_estructura_de_carpetas_con_png_sueltos_tambien_funciona(tmp_path):
    """Jugador_A/partes/cabeza.png ... sin atlas: cada pieza es un archivo."""
    pygame.init(); pygame.display.set_mode((8, 8))
    carpeta = tmp_path / "personajes" / "jugador_a"
    (carpeta / "partes").mkdir(parents=True)
    colores = {"torso": (40, 40, 120), "cabeza": (60, 160, 60)}
    for n, c in colores.items():
        s = pygame.Surface((60, 60), pygame.SRCALPHA); s.fill(c)
        pygame.image.save(s, str(carpeta / "partes" / (n + ".png")))
    (carpeta / "rig.json").write_text(json.dumps({"id": "jugador_a", "alto_ref": 150, "partes": [
        {"id": "torso", "pos": [0, -60], "pivote": [30, 55], "z": 1, "imagenes": {"normal": {"archivo": "partes/torso.png"}}},
        {"id": "cabeza", "padre": "torso", "pos": [0, -50], "pivote": [30, 55], "z": 2,
         "imagenes": {"normal": {"archivo": "partes/cabeza.png"}}}]}))
    r = RecursosVisuales(assets=tmp_path)
    p = r.personaje("jugador_a")
    assert isinstance(p, Personaje)
    p.poner_estado("feliz")                                       # las animaciones compartidas no estorban
    s = pygame.Surface((300, 300), pygame.SRCALPHA)
    for _ in range(5):
        p.actualizar(0.05); p.dibujar(s, (150, 280), 1.0)
    assert s.get_bounding_rect().h > 80


def test_jerarquia_con_ciclo_o_padre_inexistente_es_error_claro(tmp_path):
    pygame.init(); pygame.display.set_mode((8, 8))
    carpeta = tmp_path / "personajes" / "jugador_a"
    carpeta.mkdir(parents=True)
    pygame.image.save(pygame.Surface((10, 10), pygame.SRCALPHA), str(carpeta / "a.png"))
    (carpeta / "rig.json").write_text(json.dumps({"id": "x", "partes": [
        {"id": "torso", "padre": "fantasma", "pos": [0, 0], "pivote": [1, 1], "imagenes": {"n": {"archivo": "a.png"}}}]}))
    assert isinstance(RecursosVisuales(assets=tmp_path).personaje("jugador_a"), PersonajeReserva)


def test_errata_en_una_animacion_se_detecta(rec):
    d = json.loads((rec.assets / "personajes" / "jugador_a" / "rig.json").read_text(encoding="utf-8"))
    d["estados"] = {"raro": {"cara": {"boca": "sonrisa_inexistente"}, "pose": {"brazo_izqq": {"rot": 5}}}}
    errs = validar_rig(rec, rec.assets / "personajes" / "jugador_a", d)
    assert any("sonrisa_inexistente" in e for e in errs) and any("brazo_izqq" in e for e in errs)


# ------------------------------------------------------------------ efectos
def test_efecto_ausente_es_none_y_con_tira_se_anima(tmp_path):
    pygame.init(); pygame.display.set_mode((8, 8))
    (tmp_path / "efectos").mkdir()
    (tmp_path / "datos").mkdir()
    tira = pygame.Surface((90, 20), pygame.SRCALPHA)
    for i in range(3):
        tira.fill((255, 50 * i, 0, 255), (i * 30, 0, 30, 20))
    pygame.image.save(tira, str(tmp_path / "efectos" / "rayo.png"))
    (tmp_path / "datos" / "efectos.json").write_text(json.dumps({
        "rayo": {"archivo": "efectos/rayo.png", "frames": 3, "fps": 10, "loop": True},
        "no_hay": {"archivo": "efectos/no_hay.png", "frames": 3, "fps": 10}}))
    r = RecursosVisuales(assets=tmp_path, data=tmp_path / "datos")
    assert r.efecto("no_hay") is None and r.efecto("nunca_definido") is None
    e = r.efecto("rayo")
    assert isinstance(e, Efecto) and len(e.frames) == 3
    assert [e.indice(t) for t in (0, 0.1, 0.2, 0.3)] == [0, 1, 2, 0]          # bucle
    e.loop = False
    assert e.indice(5) == 2 and e.terminado(5)                                # una sola vez
    s = pygame.Surface((300, 200), pygame.SRCALPHA)
    e.dibujar_entre(s, (20, 20), (250, 150), 0.1, grosor=24)
    e.dibujar_en(s, (100, 100), 0.1, 2.0)
    assert s.get_bounding_rect().w > 100


def test_efecto_rayo_de_prueba_existe_y_carga(rec):
    assert rec.efecto("rayo_mentira") is not None


# ------------------------------------------------------------------ reacciones y marcador
def test_toda_reaccion_apunta_a_una_expresion_que_existe(rec):
    p = rec.personaje("jugador_a")
    for estado in range(1, 6):
        for rol in "AB":
            assert reacciones.por_marcador(rec, rol, estado) in p.estados
    for ev in ("popup", "delacion", "rojo", "elegir_mentira", "elegir_buena", "victoria", "derrota", "quiebra", "empate"):
        for rol in "AB":
            e = reacciones.por_evento(rec, rol, ev)
            assert e is None or e in p.estados
    assert reacciones.por_evento(rec, "A", "evento_raro") is None


def _con_S(p, S, ronda=3):
    """Fuerza una puntuación S para probar el marcador."""
    p.mundo.ronda = ronda
    w = p.cfg["puntuacion"]
    p.negocios["B"].dinero = 400
    # S = wE*E + wR*R ; fijamos R y despejamos el dinero de A
    for h in p.habitantes:
        h.L = 50                                              # R = 0
    E = S / w["w_E"]
    p.negocios["A"].dinero = int(p.negocios["B"].dinero + w["delta0"] + E * w["E_div"])


@pytest.mark.parametrize("S,estado,a", [(0, 1, 3), (5, 1, 3), (-5, 1, 3), (20, 2, 4), (60, 3, 5),
                                         (-20, 4, 2), (-60, 5, 1)])
def test_marcador_cinco_estados_suman_seis(S, estado, a):
    p = Partida(seed=1)
    _con_S(p, S)
    m = p.marcador()
    assert m["estado"] == estado and m["A"] == a and m["B"] == 6 - a and m["A"] + m["B"] == 6


def test_marcador_arranca_en_empate_y_es_simetrico():
    p = Partida(seed=1)
    assert p.marcador() == {"estado": 1, "A": 3, "B": 3}        # semana 1: aún no pasó nada
    p.iniciar_ronda()
    assert p.marcador()["estado"] == 1
    for S in (10, 30, 50):
        p1, p2 = Partida(seed=1), Partida(seed=1)
        _con_S(p1, S); _con_S(p2, -S)
        assert p1.marcador()["A"] == p2.marcador()["B"]


def test_marcador_viaja_en_el_informe_de_ambos():
    from engine.informes import generar_informe
    p = Partida(seed=2); p.iniciar_ronda()
    for j in "AB":
        m = generar_informe(p, j)["marcador"]
        assert m["A"] + m["B"] == 6 and 1 <= m["estado"] <= 5


def test_el_marcador_se_ve_en_todos_los_estados(rec):
    from visual.marcador import MarcadorVisual
    mv = MarcadorVisual()
    a, b = rec.personaje("jugador_a"), rec.personaje("jugador_b")
    s = pygame.Surface((300, 60), pygame.SRCALPHA)
    for est, A in ((1, 3), (2, 4), (3, 5), (4, 2), (5, 1)):
        marc = {"estado": est, "A": A, "B": 6 - A}
        for _ in range(60):
            mv.actualizar(1 / 30, marc)
        assert abs(mv.a - A) < 0.1
        mv.dibujar(s, (20, 10, 204, 40), marc, a.icono(36), b.icono(36))
    assert s.get_bounding_rect().w > 150


# ------------------------------------------------------------------ integración en la UI (con dibujo ENCENDIDO)
def _tecla(app, k):
    app.paso(0.01, [pygame.event.Event(pygame.KEYDOWN, key=k)])


def _avanzar(app, seg, dt=0.1):
    for _ in range(int(seg / dt)):
        app.paso(dt)


def _jugar_dibujando(rol, seed, bot="heur"):
    from ui.app import App
    from ui import escenas as E
    app = App(bot=bot, seed=seed, headless=True)                 # dibujar_activo = True
    _avanzar(app, 0.3)
    app.nueva_partida(rol); _avanzar(app, 0.8)
    escenas = set()
    for _ in range(500):
        esc = app.escena
        escenas.add(type(esc).__name__)
        if isinstance(esc, E.Final):
            break
        if isinstance(esc, E.Informe):
            _tecla(app, pygame.K_RETURN)
        elif isinstance(esc, E.Eleccion):
            _avanzar(app, 1.0)
            ok = [i for i in range(len(esc.ofs)) if esc.asequible(i)]
            if ok:
                esc.alternar(ok[-1]); app.paso(0.1); esc.confirmar()
            else:
                esc.pasar()
        elif isinstance(esc, E.Popup):
            esc._resp(True)
        elif isinstance(esc, E.Minimapa):
            _avanzar(app, 3.0)                                    # deja correr parte de la animación y reacciones
            esc.saltar(); _avanzar(app, 0.3); esc.siguiente()
        _avanzar(app, 0.7)
    return app, escenas


@pytest.mark.parametrize("rol,seed", [("A", 4), ("B", 5)])
def test_partida_completa_dibujando_con_personajes(rol, seed):
    from ui import escenas as E
    app, vistas = _jugar_dibujando(rol, seed)
    assert isinstance(app.escena, E.Final)
    assert {"Informe", "Eleccion", "Minimapa", "Final"} <= vistas
    assert app.marc is None or app.marc["A"] + app.marc["B"] == 6


def test_el_final_pone_al_ganador_feliz_y_al_perdedor_triste():
    from ui import escenas as E
    from ui.app import App
    for res, esperado_yo, esperado_otro in (("victoria", "feliz", "triste"), ("derrota", "triste", "feliz"),
                                            ("empate", "molesto", "molesto"), ("quiebra", "asustado", "feliz")):
        app = App(bot="azar", seed=1, headless=True); app.dibujar_activo = False
        app.nueva_partida("A"); _avanzar(app, 0.8)
        app.sesion.final = lambda res=res: {"yo": {"titulo": res, "texto": "x", "dinero": 1}, "motivo": "puntuacion",
                                             "dinero_A": 1, "dinero_B": 1, "L_media": 50, "nombre_B": "Roque", "rondas": 6}
        app.escena = E.Final(app)
        assert app.avatar("A").estado == esperado_yo, res
        assert app.avatar("B").estado == esperado_otro, res


def test_el_informe_pone_la_cara_segun_el_marcador():
    from ui import escenas as E
    from ui.app import App
    app = App(bot="azar", seed=2, headless=True); app.dibujar_activo = False
    app.nueva_partida("A"); _avanzar(app, 0.8)
    for est, A, ea, eb in ((3, 5, "malvado", "asustado"), (5, 1, "triste", "confiado"), (1, 3, "neutral", "neutral")):
        app.poner_marcador({"estado": est, "A": A, "B": 6 - A})
        assert app.avatar("A").estado == ea and app.avatar("B").estado == eb


def test_popup_asusta_al_personaje_y_vuelve_a_su_animo():
    from ui import escenas as E
    from ui.app import App
    app = App(bot="azar", seed=3, headless=True); app.dibujar_activo = False
    app.nueva_partida("B"); _avanzar(app, 0.8)
    app.poner_marcador({"estado": 4, "A": 2, "B": 4})
    base = app.avatar("B").estado
    app.sesion.pasiva()
    app.escena = E.Popup(app, {"texto": "El inspector...", "monto": 45, "puede": True})
    assert app.avatar("B").estado == "asustado"
    app.escena._resp(False)
    assert app.avatar("B").estado == base


def test_menu_los_personajes_reaccionan_al_raton():
    from ui import escenas as E
    from ui.app import App
    app = App(headless=True)
    app.escena = E.Menu(app)
    app.paso(0.05, [pygame.event.Event(pygame.MOUSEMOTION, pos=app.escena.b_a.rect.center, rel=(0, 0), buttons=(0, 0, 0))])
    assert app.avatar("A").estado == "malvado"
    app.paso(0.05, [pygame.event.Event(pygame.MOUSEMOTION, pos=app.escena.b_b.rect.center, rel=(0, 0), buttons=(0, 0, 0))])
    assert app.avatar("A").estado == "confiado" and app.avatar("B").estado == "feliz"


def test_minimapa_usa_el_efecto_del_usuario_si_existe_y_si_no_el_de_reserva(tmp_path):
    from ui import escenas as E
    from ui.app import App
    # con el rayo de prueba presente
    app = App(bot="heur", seed=4, headless=True)
    assert app.visual.efecto("rayo_mentira") is not None
    # y sin ningún efecto (carpeta de assets vacía + data vacía): el minimapa se dibuja igual con su dibujo de reserva
    vacio = RecursosVisuales(assets=tmp_path, data=tmp_path)
    import shutil
    shutil.copytree(RecursosVisuales().assets / "personajes", tmp_path / "personajes")
    shutil.copy(RecursosVisuales().data / "animaciones.json", tmp_path / "animaciones.json")
    app2 = App(bot="heur", seed=4, headless=True, visual=RecursosVisuales(assets=tmp_path, data=tmp_path))
    assert app2.visual.efecto("rayo_mentira") is None
    app2.nueva_partida("A"); _avanzar(app2, 0.8)
    _tecla(app2, pygame.K_RETURN); _avanzar(app2, 1.5)
    esc = app2.escena
    esc.alternar(0); esc.confirmar(); _avanzar(app2, 2.0)
    while not isinstance(app2.escena, E.Minimapa):
        _avanzar(app2, 0.5)
    _avanzar(app2, 6.0)                                           # dibuja los hilos con el dibujo de reserva


def test_el_generador_respeta_el_arte_propio(tmp_path):
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("gen", pathlib.Path(__file__).resolve().parents[1] / "tools" / "generar_assets.py")
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    carpeta = tmp_path / "jugador_x"; carpeta.mkdir()
    assert not g.es_arte_propio(str(carpeta))                              # no hay rig: se puede crear
    (carpeta / "rig.json").write_text(json.dumps({"id": "x", "partes": []}))
    assert g.es_arte_propio(str(carpeta))                                  # rig sin marca 'generado' = es tuyo
    (carpeta / "rig.json").write_text(json.dumps({"id": "x", "generado": True, "partes": []}))
    assert not g.es_arte_propio(str(carpeta))                              # lo creó el generador: se puede reemplazar
    (carpeta / "rig.json").write_text("{roto")
    assert g.es_arte_propio(str(carpeta))                                  # ante la duda, no se toca
