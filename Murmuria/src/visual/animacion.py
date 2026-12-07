"""Animación por estados + recortes: expresiones (estados), clips de fotogramas clave y capas
(respiración, parpadeo, habla, acciones puntuales). Todo es DATOS (data/visual/animaciones.json)."""
import math
import random

from .rig import Transf

CANALES = ("rot", "dx", "dy", "sx", "sy")


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def _t(v):
    """Lista [rot,dx,dy,sx,sy] (los últimos opcionales) o dict -> Transf."""
    if isinstance(v, dict):
        return Transf(v.get("rot", 0.0), v.get("dx", 0.0), v.get("dy", 0.0), v.get("sx", 1.0), v.get("sy", 1.0))
    v = list(v) + [0.0, 0.0, 0.0, 1.0, 1.0][len(v):]
    return Transf(*v[:5])


def sumar(a, b):
    """Efecto de b ENCIMA de a: rotaciones y desplazamientos se suman; escalas se multiplican."""
    return Transf(a.rot + b.rot, a.dx + b.dx, a.dy + b.dy, a.sx * b.sx, a.sy * b.sy)


def mezclar(a, b, k):
    return Transf(a.rot + (b.rot - a.rot) * k, a.dx + (b.dx - a.dx) * k, a.dy + (b.dy - a.dy) * k,
                  a.sx + (b.sx - a.sx) * k, a.sy + (b.sy - a.sy) * k)


class Clip:
    """Fotogramas clave por parte: pistas {parte: [[t, rot, dx, dy, (sx, sy)], ...]}."""
    def __init__(self, nombre, d):
        self.nombre = nombre
        self.duracion = float(d["duracion"])
        self.loop = bool(d.get("loop", False))
        self.pistas = {}
        for parte, claves in d["pistas"].items():
            self.pistas[parte] = sorted(((float(c[0]), _t(c[1:])) for c in claves), key=lambda x: x[0])

    def muestra(self, t):
        """Pose (solo las partes que toca) en el instante t."""
        if self.loop:
            t = t % self.duracion
        else:
            t = min(t, self.duracion)
        out = {}
        for parte, ks in self.pistas.items():
            if t <= ks[0][0]:
                out[parte] = ks[0][1].copia(); continue
            if t >= ks[-1][0]:
                out[parte] = ks[-1][1].copia(); continue
            for (t0, a), (t1, b) in zip(ks, ks[1:]):
                if t0 <= t <= t1:
                    out[parte] = mezclar(a, b, suave((t - t0) / (t1 - t0) if t1 > t0 else 1))
                    break
        return out

    @property
    def terminado_en(self):
        return self.duracion


class Estado:
    def __init__(self, nombre, d):
        self.nombre = nombre
        self.cara = dict(d.get("cara", {}))
        self.pose = {k: _t(v) for k, v in d.get("pose", {}).items()}
        self.clip = d.get("clip")
        self.parpadeo = d.get("parpadeo", True)


PARTES_ESTANDAR = {"cola", "pierna_izq", "pierna_der", "torso", "serape", "brazo_izq", "brazo_der",
                   "cabeza", "ojos", "cejas", "boca", "bigote", "sombrero", "_raiz"}


def validar(anim, partes, variantes_por_parte):
    """Revisa estados/clips. Las animaciones son COMPARTIDAS: un personaje puede no tener todas las piezas
    estándar (p. ej. sin cola) y se ignoran; pero un nombre que no sea de ningún esqueleto es un error
    (probable errata), y si la pieza existe sus variantes deben existir. Devuelve la lista de errores."""
    conocidas = set(partes) | PARTES_ESTANDAR
    err = []
    for en, e in anim.get("estados", {}).items():
        for p in e.get("pose", {}):
            if p not in conocidas:
                err.append("estado '%s': la parte '%s' no existe (¿errata?)" % (en, p))
        for p, v in e.get("cara", {}).items():
            if p not in conocidas:
                err.append("estado '%s': cara usa la parte '%s' (¿errata?)" % (en, p))
            elif p in partes and v not in variantes_por_parte.get(p, ()):
                err.append("estado '%s': la parte '%s' no tiene la variante '%s'" % (en, p, v))
        if e.get("clip") and e["clip"] not in anim.get("clips", {}):
            err.append("estado '%s': el clip '%s' no existe" % (en, e["clip"]))
    for cn, c in anim.get("clips", {}).items():
        for p in c.get("pistas", {}):
            if p not in conocidas:
                err.append("clip '%s': la parte '%s' no existe (¿errata?)" % (cn, p))
    return err


class Animador:
    """Calcula en cada fotograma la pose y las variantes (ojos/cejas/boca) del personaje."""
    SUAVIZADO = 7.5                 # rapidez con que la pose base alcanza su objetivo

    def __init__(self, anim, semilla=0):
        self.estados = {n: Estado(n, d) for n, d in anim.get("estados", {}).items()}
        self.clips = {n: Clip(n, d) for n, d in anim.get("clips", {}).items()}
        self.rng = random.Random(semilla)
        self.estado = "neutral" if "neutral" in self.estados else next(iter(self.estados), None)
        self.t_estado = 0.0
        self.t_total = 0.0
        self._base = {}                        # pose base suavizada
        self._temporal = None                  # (volver_a, segundos que faltan)
        self._accion = None                    # (clip, tiempo)
        self.hablando = False
        self._parpadeo_en = self.rng.uniform(1.5, 4.0)
        self._cerrado_hasta = -1.0

    # ------------------------------------------------------------------ control
    def poner_estado(self, nombre, duracion=None):
        if nombre not in self.estados:
            return False
        if duracion:
            if self._temporal is None:
                self._temporal = [self.estado, duracion]
            else:
                self._temporal[1] = duracion
        else:
            self._temporal = None
        if nombre != self.estado:
            self.estado, self.t_estado = nombre, 0.0
        return True

    def accion(self, nombre):
        if nombre in self.clips:
            self._accion = [self.clips[nombre], 0.0]
            return True
        return False

    def hablar(self, on=True):
        self.hablando = bool(on)

    # ------------------------------------------------------------------ fotograma
    def actualizar(self, dt):
        self.t_total += dt
        self.t_estado += dt
        if self._temporal is not None:
            self._temporal[1] -= dt
            if self._temporal[1] <= 0:
                volver = self._temporal[0]
                self._temporal = None
                self.estado, self.t_estado = volver, 0.0
        if self._accion is not None:
            self._accion[1] += dt
            clip = self._accion[0]
            if not clip.loop and self._accion[1] >= clip.duracion:
                self._accion = None
        e = self.estados[self.estado]
        k = 1 - math.exp(-dt * self.SUAVIZADO)
        claves = set(self._base) | set(e.pose)
        for c in claves:
            a = self._base.get(c, Transf())
            self._base[c] = mezclar(a, e.pose.get(c, Transf()), k)

    def pose_y_variantes(self):
        e = self.estados[self.estado]
        pose = {c: t.copia() for c, t in self._base.items()}
        capas = []
        if "idle" in self.clips:
            capas.append((self.clips["idle"].muestra(self.t_total), 1.0))
        if e.clip and e.clip in self.clips:
            capas.append((self.clips[e.clip].muestra(self.t_estado), suave(self.t_estado / 0.25)))
        if self._accion is not None:
            clip, t = self._accion
            env = suave(t / 0.12)
            if not clip.loop:
                env *= suave((clip.duracion - t) / 0.18)
            capas.append((clip.muestra(t), env))
        for muestra, peso in capas:
            for parte, tr in muestra.items():
                base = pose.get(parte, Transf())
                aporte = mezclar(Transf(), tr, peso) if peso < 1 else tr
                pose[parte] = sumar(base, aporte)
        var = dict(e.cara)
        if e.parpadeo and "ojos" in var:                      # parpadeo
            if self.t_total >= self._parpadeo_en:
                self._cerrado_hasta = self.t_total + 0.13
                self._parpadeo_en = self.t_total + self.rng.uniform(2.2, 5.0)
            if self.t_total < self._cerrado_hasta:
                var["ojos"] = "cerrados"
        if self.hablando and "boca" in var:                   # habla: abre y cierra la boca
            if int(self.t_total * 8) % 2 == 0:
                var["boca"] = "habla"
        return pose, var
