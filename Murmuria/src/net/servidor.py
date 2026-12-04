"""Servidor autoritativo de Murmuria: aloja la Partida y le manda a cada jugador solo SU vista.
El anfitrión también juega: se conecta a su propio servidor por 127.0.0.1 como cualquier cliente."""
import queue
import socket
import threading
import time
from pathlib import Path

from engine.config import cargar_config
from engine.informes import generar_informe
from engine.partida import Partida
from engine.vistas import datos_inicio, final_de, negocios_de, ofertas_de
from .protocolo import Lector, enviar

OPUESTO = {"A": "B", "B": "A"}


class Desconexion(Exception):
    def __init__(self, rol):
        super().__init__(rol)
        self.rol = rol


class Servidor:
    def __init__(self, rol_host="A", puerto=None, interfaz="0.0.0.0", seed=None, cfg=None, log_dir=None):
        self.cfg = cfg or cargar_config()
        self.rol_host = rol_host
        self.puerto = self.cfg["red"]["puerto"] if puerto is None else puerto
        self.interfaz, self.seed, self.log_dir = interfaz, seed, log_dir
        self.q = queue.Queue()
        self.conns = []                 # sockets aceptados
        self.rol_de = {}                # índice de conexión -> 'A'|'B'
        self.socks = {}                 # rol -> socket
        self.parar = threading.Event()
        self.terminado = threading.Event()
        self.error = None
        self.p = None
        self._srv = None

    # ------------------------------------------------------------------ ciclo de vida
    def iniciar(self):
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind((self.interfaz, self.puerto))
        self._srv.listen(4)
        self._srv.settimeout(0.2)
        self.puerto = self._srv.getsockname()[1]
        threading.Thread(target=self._aceptar, daemon=True).start()
        threading.Thread(target=self._principal, daemon=True).start()
        return self.puerto

    def detener(self):
        self.parar.set()
        for s in list(self.conns) + ([self._srv] if self._srv else []):
            try:
                s.close()
            except OSError:
                pass

    # ------------------------------------------------------------------ red
    def _aceptar(self):
        while not self.parar.is_set():
            try:
                s, _ = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            if len(self.conns) >= 2:
                try:
                    enviar(s, {"t": "LLENO"}); s.close()
                except OSError:
                    pass
                continue
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            idx = len(self.conns)
            self.conns.append(s)
            threading.Thread(target=self._leer, args=(idx, s), daemon=True).start()

    def _leer(self, idx, s):
        lec = Lector()
        try:
            while not self.parar.is_set():
                datos = s.recv(65536)
                if not datos:
                    break
                for m in lec.alimentar(datos):
                    self.q.put((idx, m))
        except (OSError, ValueError):
            pass
        self.q.put((idx, {"t": "DESC"}))

    def _enviar(self, rol, msg):
        try:
            enviar(self.socks[rol], msg)
        except OSError:
            raise Desconexion(rol)

    def _recoger(self, tipos, pendientes, timeout, r):
        """Espera mensajes de `tipos` (de la ronda r) de los roles pendientes, hasta `timeout`."""
        fin, out = time.monotonic() + timeout, {}
        while set(pendientes) - set(out):
            if self.parar.is_set():
                raise Desconexion(None)
            resto = fin - time.monotonic()
            if resto <= 0:
                break
            try:
                idx, msg = self.q.get(timeout=min(resto, 0.2))
            except queue.Empty:
                continue
            rol = self.rol_de.get(idx)
            t = msg.get("t")
            if t in ("DESC", "SALIR"):
                raise Desconexion(rol)
            if t in tipos and msg.get("r") == r and rol in pendientes and rol not in out:
                out[rol] = msg
        return out

    # ------------------------------------------------------------------ partida
    def _esperar_jugadores(self):
        hellos = {}
        while len(hellos) < 2:
            if self.parar.is_set():
                raise Desconexion(None)
            try:
                idx, msg = self.q.get(timeout=0.2)
            except queue.Empty:
                continue
            if msg.get("t") == "DESC":
                hellos.pop(idx, None)
                self.conns_caidas = True
                continue
            if msg.get("t") == "HELLO" and msg.get("v") == self.cfg["red"]["version"]:
                hellos[idx] = msg
        host_idx = next((i for i, m in hellos.items() if m.get("host")), min(hellos))
        otro = next(i for i in hellos if i != host_idx)
        self.rol_de = {host_idx: self.rol_host, otro: OPUESTO[self.rol_host]}
        self.socks = {rol: self.conns[i] for i, rol in self.rol_de.items()}

    def _principal(self):
        try:
            self._esperar_jugadores()
            self._jugar()
        except Desconexion as d:
            for rol in ("A", "B"):
                if rol != d.rol and rol in self.socks:
                    try:
                        enviar(self.socks[rol], {"t": "RIVAL_FUERA"})
                    except OSError:
                        pass
        except Exception as e:                      # error interno: avisar y cerrar
            self.error = repr(e)
            for rol in list(self.socks):
                try:
                    enviar(self.socks[rol], {"t": "ERROR", "msg": "Error del servidor: %s" % e})
                except OSError:
                    pass
        finally:
            if self.p and self.log_dir:
                try:
                    d = Path(self.log_dir); d.mkdir(parents=True, exist_ok=True)
                    (d / ("red_%s.txt" % (self.seed if self.seed is not None else int(time.time())))).write_text(
                        self.p.log.texto(), encoding="utf-8")
                except OSError:
                    pass
            time.sleep(0.3)                          # deja vaciar los envíos antes de cerrar
            self.terminado.set()
            self.detener()

    def _jugar(self):
        cfg, rd = self.cfg, self.cfg["red"]
        p = self.p = Partida(cfg=cfg, seed=self.seed)
        for rol in ("A", "B"):
            self._enviar(rol, dict(datos_inicio(p, rol), t="START"))
        while True:
            if not p.iniciar_ronda():
                for rol in ("A", "B"):
                    self._enviar(rol, {"t": "FINAL", "final": final_de(p, rol)})
                return
            r = p.mundo.ronda
            for rol in ("A", "B"):
                self._enviar(rol, {"t": "RONDA", "r": r, "informe": generar_informe(p, rol),
                                   "ofertas": ofertas_de(p, rol)})
            self._recoger({"LISTO"}, {"A", "B"}, rd["timeout_listo_s"], r)   # ambos leyeron el informe
            for rol in ("A", "B"):
                self._enviar(rol, {"t": "EMPIEZA", "r": r, "tiempo": cfg["tiempo_eleccion_s"]})
            out = self._recoger({"ELEGIR", "PASIVA"}, {"A", "B"}, cfg["tiempo_eleccion_s"] + rd["gracia_s"], r)
            for rol in ("A", "B"):
                m = out.get(rol)
                if m and m["t"] == "ELEGIR":
                    try:
                        p.elegir(rol, m.get("ids", []))
                        continue
                    except (ValueError, KeyError):
                        pass
                p.pasiva(rol)                           # sin respuesta o inválida = acción pasiva
            pops = p.ventanas_pendientes()
            for pop in pops:
                self._enviar(pop.jugador, {"t": "POPUP", "r": r, "texto": pop.texto, "monto": pop.monto,
                                           "puede": p.negocios[pop.jugador].dinero >= pop.monto})
            resp = self._recoger({"RESP"}, {x.jugador for x in pops}, cfg["popup_s"] + rd["gracia_s"], r) if pops else {}
            for pop in pops:
                p.responder(pop.jugador, bool(resp.get(pop.jugador, {}).get("paga", False)))
            p.resolver()
            for rol in ("A", "B"):
                self._enviar(rol, {"t": "RESULTADO", "r": r, "vista": p.vista_minimapa(rol),
                                   "negocios": negocios_de(p, rol)})
            if p.terminada:
                for rol in ("A", "B"):
                    self._enviar(rol, {"t": "FINAL", "final": final_de(p, rol)})
                return
