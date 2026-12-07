"""Protocolo de Murmuria: un objeto JSON por línea (UTF-8) sobre TCP.

Cliente -> servidor            Servidor -> cliente
  HELLO {v, host, rol_pref}      START {rol, nombre_B, rondas, tiempos..., consejos}
  LISTO {r}                      RONDA {r, informe, ofertas}
  ELEGIR {r, ids} | PASIVA {r}   EMPIEZA {r, tiempo}      (ambos listos: arranca el reloj)
  RESP {r, paga}                 POPUP {r, texto, monto, puede}
  SALIR {}                       RESULTADO {r, vista, negocios}
                                 FINAL {final}
                                 RIVAL_FUERA {}   LLENO {}   ERROR {msg}
Cada jugador solo recibe SU informe, SUS ofertas y SU vista del minimapa (filtrada en el motor).
"""
import json

SEP = b"\n"
MAX_LINEA = 1_000_000


def codificar(msg):
    return json.dumps(msg, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + SEP


class Lector:
    """Acumula bytes y devuelve los mensajes completos (tolera mensajes partidos o pegados)."""

    def __init__(self):
        self.buf = b""

    def alimentar(self, datos):
        self.buf += datos
        if len(self.buf) > MAX_LINEA and SEP not in self.buf:
            raise ValueError("línea demasiado larga")
        out = []
        while SEP in self.buf:
            linea, self.buf = self.buf.split(SEP, 1)
            if linea.strip():
                out.append(json.loads(linea.decode("utf-8")))
        return out


def no_nativo_json(obj, ruta="msg"):
    """Devuelve la lista de lugares donde `obj` NO sobreviviría intacto a JSON (claves que no son texto,
    tuplas, conjuntos, floats raros...). Vacía = seguro de enviar. Úsalo en pruebas."""
    malos = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                malos.append("%s: clave %r (%s) no es texto" % (ruta, k, type(k).__name__))
            malos += no_nativo_json(v, "%s.%s" % (ruta, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            malos += no_nativo_json(v, "%s[%d]" % (ruta, i))
    elif isinstance(obj, (tuple, set, frozenset)):
        malos.append("%s: %s se convierte en lista" % (ruta, type(obj).__name__))
    elif isinstance(obj, float) and (obj != obj or obj in (float("inf"), float("-inf"))):
        malos.append("%s: float no finito" % ruta)
    elif not isinstance(obj, (str, int, float, bool, type(None))):
        malos.append("%s: tipo %s no es JSON" % (ruta, type(obj).__name__))
    return malos


def enviar(sock, msg):
    sock.sendall(codificar(msg))


def ips_locales():
    """IPs de esta PC (para decírselas al otro jugador). No envía tráfico a internet."""
    import socket
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.append(s.getsockname()[0]); s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip not in ips and not ip.startswith("127."):
                ips.append(ip)
    except OSError:
        pass
    return ips or ["127.0.0.1"]
