"""SesionRed: la misma interfaz que SesionLocal pero hablando con un servidor por TCP.
Un hilo lee mensajes y actualiza el estado; la UI solo consulta (nunca se bloquea)."""
import socket
import threading
from collections import deque

from .protocolo import Lector, enviar


class OfertaVista:
    """Oferta tal como llega por red (misma forma que engine.modelos.Oferta para la UI)."""
    def __init__(self, d):
        self.id, self.coste, self.puede, self.especial = d["id"], d["coste"], d["puede"], d["especial"]
        self.carta, self.mentira_txt = d["carta"], d.get("mentira_txt")

    @property
    def mentira(self):
        return self.mentira_txt


class SesionRed:
    def __init__(self, host, puerto, es_host=False, version=1, timeout=6.0):
        self.host, self.puerto, self.es_host, self.version, self.timeout = host, puerto, es_host, version, timeout
        self.error = None
        self.estado = "conectando"          # conectando | esperando_rival | jugando | error
        self.iniciado = False
        self.rol = None
        self.nombre_B = None
        self.total_rondas = 6
        self.tiempo_eleccion, self.tiempo_popup, self.tiempo_minimapa = 15, 4, 10
        self.consejos = ["…"]
        self.ronda = 0
        self.mensajes = []                  # registro de lo recibido (para pruebas de privacidad)
        self._lock = threading.Lock()
        self._cola = deque()
        self._informe, self._ofertas = None, []
        self._empieza = False
        self._popup, self._resultado, self._final = None, None, None
        self._sock = None
        self._cerrando = False
        self._enviar_lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    # ------------------------------------------------------------------ hilo de lectura
    def _run(self):
        try:
            self._sock = socket.create_connection((self.host, self.puerto), timeout=self.timeout)
            self._sock.settimeout(None)
            self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            self._fallar("No se pudo conectar a %s:%s. ¿La IP es correcta y el otro jugador ya creó la partida?"
                         % (self.host, self.puerto))
            return
        self.estado = "esperando_rival"
        self._enviar({"t": "HELLO", "v": self.version, "host": self.es_host})
        lec = Lector()
        try:
            while True:
                datos = self._sock.recv(65536)
                if not datos:
                    break
                for m in lec.alimentar(datos):
                    self._manejar(m)
        except (OSError, ValueError):
            pass
        if not self._cerrando and self._final is None and self.error is None:
            self._fallar("Se perdió la conexión con la partida.")

    def _fallar(self, txt):
        if self.error is None:
            self.error = txt
        self.estado = "error"

    def _manejar(self, m):
        t = m.get("t")
        with self._lock:
            self.mensajes.append(m)
            if t == "START":
                self.rol, self.nombre_B, self.total_rondas = m["rol"], m["nombre_B"], m["rondas"]
                self.tiempo_eleccion, self.tiempo_popup, self.tiempo_minimapa = m["tiempo_eleccion"], m["popup"], m["minimapa"]
                self.consejos = m["consejos"] or ["…"]
                self.iniciado, self.estado = True, "jugando"
            elif t == "RONDA":
                self._cola.append(("RONDA", m))
            elif t == "EMPIEZA":
                if m["r"] == self.ronda:
                    self._empieza = True
            elif t == "POPUP":
                if m["r"] == self.ronda:
                    self._popup = {"texto": m["texto"], "monto": m["monto"], "puede": m["puede"]}
            elif t == "RESULTADO":
                if m["r"] == self.ronda:
                    self._resultado = m
            elif t == "FINAL":
                self._final = m["final"]
                self._cola.append(("FINAL", m))
            elif t == "RIVAL_FUERA":
                self._fallar("Tu rival se desconectó. La partida terminó.")
            elif t == "LLENO":
                self._fallar("La partida ya tiene dos jugadores.")
            elif t == "ERROR":
                self._fallar(m.get("msg", "Error del servidor."))

    def _enviar(self, msg):
        try:
            with self._enviar_lock:
                enviar(self._sock, msg)
        except (OSError, AttributeError):
            if not self._cerrando:
                self._fallar("Se perdió la conexión con la partida.")

    # ------------------------------------------------------------------ interfaz de Sesion
    @property
    def terminada(self):
        return self._final is not None

    def iniciar_ronda(self):
        """No bloquea: 'ok' (hay ronda), 'fin' (terminó la partida) o 'espera'."""
        with self._lock:
            if not self._cola:
                return "espera"
            tipo, m = self._cola.popleft()
            if tipo == "FINAL":
                return "fin"
            self.ronda, self._informe = m["r"], m["informe"]
            self._ofertas = [OfertaVista(o) for o in m["ofertas"]]
            self._empieza, self._popup, self._resultado = False, None, None
            return "ok"

    def informe(self):
        return self._informe

    def ofertas(self):
        return list(self._ofertas)

    def etiqueta_mentira(self, oferta):
        return oferta.mentira_txt

    def listo(self):
        self._enviar({"t": "LISTO", "r": self.ronda})

    def puede_elegir(self):
        return self._empieza

    def elegir(self, ids):
        self._enviar({"t": "ELEGIR", "r": self.ronda, "ids": list(ids)})

    def pasiva(self):
        self._enviar({"t": "PASIVA", "r": self.ronda})

    def estado_post(self):
        with self._lock:
            if self._resultado is not None:
                return "resultado"
            return "popup" if self._popup else "esperando"

    def popup(self):
        return self._popup

    def responder(self, paga):
        with self._lock:
            self._popup = None
        self._enviar({"t": "RESP", "r": self.ronda, "paga": bool(paga)})

    def resolver(self):
        if self._resultado is None:
            raise RuntimeError("el resultado aún no llegó")
        return self._resultado["vista"]

    def negocios(self):
        if self._resultado is not None:
            return self._resultado["negocios"]
        return self._informe["negocios"]

    def final(self):
        return self._final

    def consejo(self, n):
        return self.consejos[n % len(self.consejos)]

    def cerrar(self):
        self._cerrando = True
        try:
            if self._sock:
                self._enviar({"t": "SALIR"})
                self._sock.close()
        except OSError:
            pass
