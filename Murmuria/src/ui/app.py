"""Aplicación pygame de Murmuria (local contra bot, o en red entre dos PCs)."""
import os
import sys
from pathlib import Path
import pygame
from engine.config import cargar_config
from . import tema as T
from . import papel as P
from .escenas import Menu, Informe, Sala, ErrorRed, Final, MenuRed, TutorialVisual, UnirseIP
from .sesion import SesionLocal
from visual import reacciones
from visual.marcador import MarcadorVisual
from visual.recursos import RecursosVisuales

_ARCH_IP = Path.home() / ".murmuria_ip"


class App:
    def __init__(self, bot="heur", seed=None, headless=False, cfg=None, visual=None):
        pygame.init()
        pygame.display.set_caption("Murmuria")
        flags = 0 if headless else (pygame.FULLSCREEN | pygame.SCALED)
        #flags = 0 if headless else (pygame.SCALED | pygame.RESIZABLE)
        self.pantalla = pygame.display.set_mode((T.W, T.H), flags)
        self.reloj = pygame.time.Clock()
        self.cfg = cfg or cargar_config()
        self.headless = headless
        self.bot, self.seed, self.salir = bot, seed, False
        self.sesion, self.servidor = None, None
        self.mouse = (0, 0)
        self.headless = headless
        self.ultima_ip = self._leer_ip()
        self.visual = visual or RecursosVisuales()
        self.avatares = {}
        self.marc = None                    # último marcador (1..5) recibido en un informe
        self.marcador_visual = MarcadorVisual()
        self.escena = Menu(self)
        self.trans = None
        self.dibujar_activo = True          # las pruebas de lógica lo apagan para ir rápido
        self.ultimo = pygame.Surface((T.W, T.H))

    # ---- personajes (rig de recortes) y marcador
    def avatar(self, rol):
        """El personaje de 'A' o 'B' (se crea una vez y se reutiliza en todas las escenas)."""
        if rol not in self.avatares:
            self.avatares[rol] = self.visual.personaje("jugador_a" if rol == "A" else "jugador_b",
                                                       semilla=1 if rol == "A" else 2)
        return self.avatares[rol]

    def poner_marcador(self, marc):
        """Guarda el marcador y hace que ambos personajes reaccionen a cómo va la partida."""
        self.marc = marc
        for r in "AB":
            self.avatar(r).poner_estado(reacciones.por_marcador(self.visual, r, marc["estado"]))

    def estado_base(self, rol):
        return reacciones.por_marcador(self.visual, rol, self.marc["estado"]) if self.marc else "neutral"

    def reaccionar(self, rol, evento, duracion=2.0):
        est = reacciones.por_evento(self.visual, rol, evento)
        if est:
            self.avatar(rol).poner_estado(est, duracion)

    def dibujar_marcador(self, s, rect=(1058, 64, 204, 40)):
        if self.marc:
            self.marcador_visual.dibujar(s, rect, self.marc, self.avatar("A").icono(36), self.avatar("B").icono(36))

    # ---- IP recordada
    def _leer_ip(self):
        if self.headless:                       # las pruebas no leen ni escriben en el disco del usuario
            return ""
        try:
            return _ARCH_IP.read_text(encoding="utf-8").strip()[:60]
        except OSError:
            return ""

    def guardar_ip(self, txt):
        self.ultima_ip = txt
        if self.headless:
            return
        try:
            _ARCH_IP.write_text(txt, encoding="utf-8")
        except OSError:
            pass

    # ---- cómo empieza una partida
    def nueva_partida(self, rol):
        self.cerrar_red()
        self.sesion = SesionLocal(rol=rol, bot=self.bot, seed=self.seed)
        self.sesion.iniciar_ronda()
        self.escena.sig = TutorialVisual(self, rol)


    def crear_red(self, rol):
        """Anfitrión: levanta el servidor y se conecta a él por 127.0.0.1 como un cliente más."""
        from net.servidor import Servidor
        from net.cliente import SesionRed
        from net.protocolo import ips_locales
        self.cerrar_red()
        try:
            self.servidor = Servidor(rol_host=rol, seed=self.seed, cfg=self.cfg,
                                     log_dir=Path(__file__).resolve().parents[2] / "logs")
            puerto = self.servidor.iniciar()
        except OSError as e:
            self.servidor = None
            self.escena.sig = ErrorRed(self, "No se pudo crear la partida: %s (¿el puerto ya está en uso?)" % e)
            return
        self.sesion = SesionRed("127.0.0.1", puerto, es_host=True, version=self.cfg["red"]["version"])
        self.escena.sig = Sala(self, ips_locales(), puerto)

    def unirse_red(self, host, puerto):
        from net.cliente import SesionRed
        self.cerrar_red()
        self.sesion = SesionRed(host, puerto, version=self.cfg["red"]["version"])
        self.escena.sig = Sala(self)

    def cerrar_red(self):
        if self.sesion is not None:
            self.sesion.cerrar()
        if self.servidor is not None:
            self.servidor.detener()
        self.sesion, self.servidor, self._error_mostrado = None, None, False
        self.marc = None

    def volver_menu(self):
        self.cerrar_red()
        self.escena.sig = Menu(self)

    # ---- un fotograma (separado del bucle para poder probarlo sin ventana)
    def paso(self, dt, eventos=()):
        for e in eventos:
            if e.type == pygame.QUIT:
                self.salir = True
            if hasattr(e, "pos"):
                self.mouse = e.pos
            if not (self.trans and self.trans.activa):
                self.escena.evento(e)
        if not self.headless:
            self.mouse = pygame.mouse.get_pos()
        self._vigilar_error()
        for av in self.avatares.values():
            av.actualizar(dt)
        if self.marc:
            self.marcador_visual.actualizar(dt, self.marc)
        if self.trans and self.trans.activa:
            self.trans.avanzar(dt)
        else:
            self.trans = None
            self.escena.actualizar(dt)
        if self.escena.sig is not None and not (self.trans and self.trans.activa):
            nueva, self.escena.sig = self.escena.sig, None
            self.trans = P.Transicion(self.ultimo)
            self.escena = nueva
        if self.dibujar_activo:
            self.escena.dibujar(self.pantalla)
            if self.trans and self.trans.activa:
                self.trans.dibujar(self.pantalla)
            self.ultimo = self.pantalla.copy()

    def _vigilar_error(self):
        """Si la red falla (rival se va, se cae la conexión) se muestra una pantalla clara."""
        s = self.sesion
        err = getattr(s, "error", None)
        if err and not getattr(self, "_error_mostrado", False) and not isinstance(self.escena, (ErrorRed, Final)):
            self._error_mostrado = True
            self.escena.sig = ErrorRed(self, err)

    def bucle(self):
        while not self.salir:
            dt = min(0.05, self.reloj.tick(60) / 1000.0)
            self.paso(dt, pygame.event.get())
            pygame.display.flip()
        self.cerrar_red()
        pygame.quit()


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Murmuria")
    ap.add_argument("--bot", choices=["azar", "heur"], default="heur")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--rol", choices=["A", "B"], default=None, help="partida local: saltar el menú")
    ap.add_argument("--crear", choices=["A", "B"], default=None, help="crear partida en red con ese rol")
    ap.add_argument("--unirse", metavar="IP[:PUERTO]", default=None, help="unirse a una partida en red")
    a = ap.parse_args(argv)
    app = App(bot=a.bot, seed=a.seed)
    if a.rol:
        app.nueva_partida(a.rol)
    elif a.crear:
        app.crear_red(a.crear)
    elif a.unirse:
        from .escenas import parsear_destino
        host, puerto = parsear_destino(a.unirse, app.cfg["red"]["puerto"])
        app.unirse_red(host, puerto)
    app.bucle()


if __name__ == "__main__":
    main()
