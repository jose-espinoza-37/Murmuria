"""Un jugador automático que se conecta por red (para probar sin segunda PC):
   python tools/bot_red.py 127.0.0.1 [puerto]"""
import random
import threading
import time

from .cliente import SesionRed


class BotRed:
    def __init__(self, host, puerto, semilla=None, pausa=0.02):
        self.s = SesionRed(host, puerto)
        self.r = random.Random(semilla)
        self.pausa = pausa
        self.parar = threading.Event()
        self.hilo = threading.Thread(target=self._run, daemon=True)
        self.hilo.start()

    def _esperar(self, cond, limite=60.0):
        fin = time.monotonic() + limite
        while not cond():
            if self.parar.is_set() or self.s.error or time.monotonic() > fin:
                return False
            time.sleep(self.pausa)
        return True

    def _elegir(self):
        caja = self.s.informe()["dinero"]
        ok = [o for o in self.s.ofertas() if o.puede and o.coste <= caja]
        if not ok:
            self.s.pasiva(); return
        esp = [o for o in ok if o.especial]
        norm = [o for o in ok if not o.especial]
        if esp and norm and self.r.random() < 0.5 and norm[0].coste + esp[0].coste <= caja:
            self.s.elegir([norm[0].id, esp[0].id])
        else:
            self.s.elegir([self.r.choice(ok).id])

    def _run(self):
        s = self.s
        if not self._esperar(lambda: s.iniciado or s.error, 120):
            return
        while not self.parar.is_set() and not s.error:
            res = "espera"
            while res == "espera":
                if self.parar.is_set() or s.error:
                    return
                res = s.iniciar_ronda()
                if res == "espera":
                    time.sleep(self.pausa)
            if res == "fin":
                return
            s.listo()
            if not self._esperar(s.puede_elegir):
                return
            self._elegir()
            while True:
                if self.parar.is_set() or s.error:
                    return
                est = s.estado_post()
                if est == "popup":
                    s.responder(self.r.random() < 0.6)
                elif est == "resultado":
                    break
                time.sleep(self.pausa)

    def cerrar(self):
        self.parar.set()
        self.s.cerrar()
