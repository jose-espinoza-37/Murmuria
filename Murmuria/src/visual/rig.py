"""Rig de recortes (cutout): partes con jerarquía y pivotes. El cuerpo se queda; se mueven las partes.

Convenciones:
  * Coordenadas del rig en píxeles; (0,0) = los pies, y hacia abajo.
  * `pos` de una parte = dónde está SU pivote, medido desde el pivote de su padre (en el sistema del padre).
  * Ángulos en grados, POSITIVO = sentido de las agujas del reloj en pantalla.
"""
import math
from dataclasses import dataclass

import pygame


@dataclass
class Transf:
    """Cambio animado de una parte (se suma/multiplica sobre su posición de reposo)."""
    rot: float = 0.0
    dx: float = 0.0
    dy: float = 0.0
    sx: float = 1.0
    sy: float = 1.0

    def copia(self):
        return Transf(self.rot, self.dx, self.dy, self.sx, self.sy)


def girar(x, y, grados):
    a = math.radians(grados)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def con_borde(surf, pivote, borde=2, color=(255, 253, 247)):
    """Contorno blanco de papel recortado (sin sombra). Devuelve (surface, pivote_ajustado)."""
    if borde <= 0:
        return surf, pivote
    m = pygame.mask.from_surface(surf, 40)
    pad = borde + 1
    w, h = surf.get_size()
    out = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    blanco = m.to_surface(setcolor=tuple(color) + (255,), unsetcolor=(0, 0, 0, 0))
    for dx in range(-borde, borde + 1):
        for dy in range(-borde, borde + 1):
            if dx * dx + dy * dy <= borde * borde + 1:
                out.blit(blanco, (pad + dx, pad + dy))
    out.blit(surf, (pad, pad))
    return out, (pivote[0] + pad, pivote[1] + pad)


class Imagen:
    def __init__(self, surf, pivote):
        self.surf, self.pivote = surf, tuple(pivote)
        self._volteada = None

    def volteada(self):
        if self._volteada is None:
            self._volteada = (pygame.transform.flip(self.surf, True, False),
                              (self.surf.get_width() - self.pivote[0], self.pivote[1]))
        return self._volteada


class Parte:
    def __init__(self, id_, padre, pos, z, imagenes, defecto):
        self.id, self.padre, self.pos, self.z = id_, padre, tuple(pos), z
        self.imagenes = imagenes            # nombre de variante -> Imagen
        self.defecto = defecto


class Rig:
    def __init__(self, partes, alto_ref=300, ancho_ref=200, sombra=(110, 22)):
        self.partes = {p.id: p for p in partes}
        self.alto_ref, self.ancho_ref, self.sombra = alto_ref, ancho_ref, sombra
        self.orden = self._orden_topologico()
        self.por_z = sorted(self.orden, key=lambda i: (self.partes[i].z, self.orden.index(i)))
        self._cache = {}

    def _orden_topologico(self):
        orden, vistos = [], set()

        def visita(i, pila=()):
            if i in vistos:
                return
            if i in pila:
                raise ValueError("ciclo en la jerarquía: %s" % i)
            p = self.partes[i]
            if p.padre is not None:
                if p.padre not in self.partes:
                    raise ValueError("el padre '%s' de '%s' no existe" % (p.padre, i))
                visita(p.padre, pila + (i,))
            vistos.add(i); orden.append(i)
        for i in self.partes:
            visita(i)
        return orden

    # ------------------------------------------------------------------ cálculo
    def calcular(self, pose, fx=1):
        """Posición/rotación/escala del pivote de cada parte en el mundo del rig (sin escala global)."""
        raiz = pose.get("_raiz") or Transf()
        base = (raiz.dx * fx, raiz.dy, raiz.rot * fx, raiz.sx, raiz.sy)
        mundo = {}
        for i in self.orden:
            p = self.partes[i]
            t = pose.get(i) or Transf()
            px, py, pr, psx, psy = base if p.padre is None else mundo[p.padre]
            lx, ly = (p.pos[0] + t.dx) * psx * fx, (p.pos[1] + t.dy) * psy
            rx, ry = girar(lx, ly, pr)
            mundo[i] = (px + rx, py + ry, pr + t.rot * fx, psx * t.sx, psy * t.sy)
        return mundo

    # ------------------------------------------------------------------ dibujo
    def _imagen_transformada(self, img, rot, sx, sy, fx):
        clave = (id(img), round(rot * 2) / 2, round(sx, 2), round(sy, 2), fx)
        r = self._cache.get(clave)
        if r is None:
            surf, piv = img.volteada() if fx < 0 else (img.surf, img.pivote)
            if abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01:
                w, h = surf.get_size()
                nw, nh = max(1, int(w * sx)), max(1, int(h * sy))
                surf = pygame.transform.smoothscale(surf, (nw, nh))
                piv = (piv[0] * nw / w, piv[1] * nh / h)
            ang = clave[1]
            cx, cy = surf.get_width() / 2 - piv[0], surf.get_height() / 2 - piv[1]    # pivote -> centro
            if ang:
                surf = pygame.transform.rotate(surf, -ang)
            if len(self._cache) > 3000:
                self._cache.clear()
            r = self._cache[clave] = (surf, cx, cy)
        return r

    def dibujar(self, destino, pos, escala=1.0, pose=None, variantes=None, flip=False,
                solo=None, ancla=None, sombra=True):
        """Dibuja el personaje. `pos` = pies (o el pivote de `ancla` si se indica). `solo` = ids a dibujar."""
        pose, variantes = pose or {}, variantes or {}
        fx = -1 if flip else 1
        mundo = self.calcular(pose, fx)
        ox, oy = pos
        if ancla is not None:
            ox -= mundo[ancla][0] * escala
            oy -= mundo[ancla][1] * escala
        if sombra and solo is None:
            raiz = pose.get("_raiz") or Transf()
            alto = max(0.0, -raiz.dy)
            k = max(0.55, 1 - alto / 220.0)
            w, h = int(self.sombra[0] * escala * k), int(self.sombra[1] * escala * k)
            if w > 2 and h > 2:
                sh = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(sh, (50, 30, 15, 70), sh.get_rect())
                destino.blit(sh, sh.get_rect(center=(ox + raiz.dx * fx * escala, oy + 3 * escala)))
        for i in self.por_z:
            if solo is not None and i not in solo:
                continue
            p = self.partes[i]
            img = p.imagenes.get(variantes.get(i)) or p.imagenes[p.defecto]
            x, y, rot, sx, sy = mundo[i]
            surf, cx, cy = self._imagen_transformada(img, rot, sx * escala, sy * escala, fx)
            vx, vy = girar(cx, cy, rot)                                      # pivote -> centro, ya girado
            destino.blit(surf, surf.get_rect(center=(ox + x * escala + vx, oy + y * escala + vy)))
