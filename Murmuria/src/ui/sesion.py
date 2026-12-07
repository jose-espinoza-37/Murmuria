"""Sesion: la ÚNICA puerta entre la interfaz y el juego.
La UI nunca importa Partida. En la Fase 4 habrá una SesionRed con la misma interfaz."""
from engine.partida import Partida
from engine.bots import BotAzar, BotHeuristico
from engine.informes import generar_informe
from engine.vistas import consejos_de, final_de


class SesionLocal:
    def __init__(self, rol="B", bot="heur", seed=None, nombre_B=None):
        self.rol = rol
        self.rival = "A" if rol == "B" else "B"
        self.p = Partida(seed=seed, nombre_B=nombre_B)
        cls = BotHeuristico if bot == "heur" else BotAzar
        self.bot = cls(None if seed is None else seed + 99)
        self._elegido = False
        self.error = None                # (la sesión de red usa esto para avisar de desconexiones)

    # ---- datos fijos
    @property
    def total_rondas(self):
        return self.p.cfg["rondas"]

    @property
    def tiempo_eleccion(self):
        return self.p.cfg["tiempo_eleccion_s"]

    @property
    def tiempo_popup(self):
        return self.p.cfg["popup_s"]

    @property
    def tiempo_minimapa(self):
        return self.p.cfg["minimapa_s"]

    @property
    def nombre_B(self):
        return self.p.nombre_B

    # ---- flujo de ronda
    def iniciar_ronda(self):
        """No bloquea. Devuelve 'ok' (hay ronda) o 'fin' (terminó la partida)."""
        ok = self.p.iniciar_ronda()
        self._elegido = False
        if ok:                       # el bot decide ya (la elección es simultánea; el orden no importa)
            ids = self.bot.elegir(self.p, self.rival, self.p.ronda.ofertas[self.rival])
            if ids:
                self.p.elegir(self.rival, ids)
            else:
                self.p.pasiva(self.rival)
        return "ok" if ok else "fin"

    def listo(self):
        """Leí el informe (en red avisa al servidor; aquí no hace falta)."""

    def puede_elegir(self):
        return True

    def estado_post(self):
        """Tras elegir: 'popup' (me preguntan algo), 'resultado' (ya se puede ver el minimapa)."""
        return "popup" if self.popup() else "resultado"

    def cerrar(self):
        pass

    @property
    def ronda(self):
        return self.p.mundo.ronda

    @property
    def terminada(self):
        return self.p.terminada

    def informe(self):
        return generar_informe(self.p, self.rol)

    def ofertas(self):
        return list(self.p.ronda.ofertas[self.rol])

    def etiqueta_mentira(self, oferta):
        """Nombre de la mentira que lleva una carta (si la lleva)."""
        for e in oferta.carta["efectos"]:
            if e["efecto"] == "sembrar":
                m = oferta.mentira if e["mentira"] == "@auto" else e["mentira"]
                return self.p.mentiras[m]["nombre"]
        return None

    def elegir(self, ids):
        self.p.elegir(self.rol, ids)
        self._elegido = True
        self._bot_responde()

    def pasiva(self):
        self.p.pasiva(self.rol)
        self._elegido = True
        self._bot_responde()

    def _bot_responde(self):
        for pop in self.p.ventanas_pendientes():
            if pop.jugador == self.rival:
                self.p.responder(self.rival, self.bot.responder(self.p, pop))

    def popup(self):
        """Ventana emergente pendiente para MÍ (o None)."""
        for pop in self.p.ventanas_pendientes():
            if pop.jugador == self.rol:
                return {"texto": pop.texto, "monto": pop.monto,
                        "puede": self.p.negocios[self.rol].dinero >= pop.monto}
        return None

    def responder(self, paga):
        self.p.responder(self.rol, paga)

    def resolver(self):
        self.p.resolver()
        return self.p.vista_minimapa(self.rol)

    def negocios(self):
        """Lo que mi jugador puede ver de los negocios (nombre, estado, activo)."""
        return self.informe()["negocios"]

    # ---- final
    def final(self):
        return final_de(self.p, self.rol)

    def consejo(self, n):
        c = consejos_de(self.p, self.rol)
        return c[n % len(c)]
