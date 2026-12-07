"""Efectos animados por tiras de fotogramas (rayos de mentira, destellos, pulsos...).
Si el archivo aún no existe, `recursos.efecto(nombre)` devuelve None y la UI usa su dibujo de reserva."""
import math

import pygame


class Efecto:
    def __init__(self, nombre, frames, fps=12, loop=True):
        self.nombre, self.frames, self.fps, self.loop = nombre, frames, float(fps), loop
        self._cache = {}

    @classmethod
    def cargar(cls, rec, nombre, d):
        """d = {"archivo": "efectos/rayo.png", "frames": 6, "fps": 14, "loop": true} (tira HORIZONTAL)."""
        tira = rec.imagen(rec.assets / d["archivo"])
        if tira is None:
            return None
        n = max(1, int(d.get("frames", 1)))
        w = tira.get_width() // n
        if w < 1:
            rec._falta(d["archivo"], "tira demasiado pequeña")
            return None
        frames = [tira.subsurface((i * w, 0, w, tira.get_height())).copy() for i in range(n)]
        return cls(nombre, frames, d.get("fps", 12), d.get("loop", True))

    def indice(self, t):
        i = int(max(0.0, t) * self.fps)
        return i % len(self.frames) if self.loop else min(i, len(self.frames) - 1)

    def terminado(self, t):
        return (not self.loop) and t * self.fps >= len(self.frames)

    def frame(self, t):
        return self.frames[self.indice(t)]

    def dibujar_en(self, destino, centro, t, escala=1.0, angulo=0.0):
        f = self.frame(t)
        if escala != 1.0:
            f = pygame.transform.smoothscale(f, (max(1, int(f.get_width() * escala)), max(1, int(f.get_height() * escala))))
        if angulo:
            f = pygame.transform.rotate(f, -angulo)
        destino.blit(f, f.get_rect(center=centro))

    def dibujar_entre(self, destino, a, b, t, grosor=None):
        """Estira el fotograma (que se dibuja de izquierda a derecha) desde `a` hasta `b`."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        largo = max(6, int(math.hypot(dx, dy)))
        f = self.frame(t)
        k = (grosor or f.get_height()) / f.get_height()
        clave = (self.indice(t), largo, round(k, 2))
        img = self._cache.get(clave)
        if img is None:
            if len(self._cache) > 400:
                self._cache.clear()
            img = self._cache[clave] = pygame.transform.smoothscale(f, (largo, max(2, int(f.get_height() * k))))
        ang = math.degrees(math.atan2(dy, dx))
        img = pygame.transform.rotate(img, -ang)
        destino.blit(img, img.get_rect(center=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)))
