"""Herramientas de dibujo 'papel recortado': contorno blanco, sombra, esquinas irregulares,
botones, texto con saltos de línea y el efecto de pasar página."""
import math
import random
import pygame
from . import tema as T

_fuentes = {}


def fuente(tam, negrita=False):
    k = (tam, negrita)
    if k not in _fuentes:
        f = pygame.font.Font(None, tam)
        f.set_bold(negrita)
        _fuentes[k] = f
    return _fuentes[k]


def wrap(texto, f, ancho):
    lineas = []
    for parr in texto.split("\n"):
        actual = ""
        for pal in parr.split(" "):
            prueba = (actual + " " + pal).strip()
            if f.size(prueba)[0] <= ancho:
                actual = prueba
            else:
                if actual:
                    lineas.append(actual)
                actual = pal
        lineas.append(actual)
    return lineas


def texto(surf, s, f, color, pos, ancho=None, centrado=False, interlineado=1.0):
    """Dibuja texto (con saltos si hay ancho). Devuelve la altura usada."""
    lineas = wrap(s, f, ancho) if ancho else [s]
    y = pos[1]
    for ln in lineas:
        img = f.render(ln, True, color)
        x = pos[0] + ((ancho - img.get_width()) // 2 if (centrado and ancho) else 0)
        if centrado and not ancho:
            x = pos[0] - img.get_width() // 2
        surf.blit(img, (x, y))
        y += int(f.get_linesize() * interlineado)
    return y - pos[1]


def recortar(surf, borde=3, sombra=(3, 5), alpha=85):
    """Convierte un sprite en 'papel recortado': contorno blanco + sombra proyectada."""
    m = pygame.mask.from_surface(surf, 40)
    pad = borde + max(sombra) + 2
    w, h = surf.get_size()
    out = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    sil = m.to_surface(setcolor=(0, 0, 0, alpha), unsetcolor=(0, 0, 0, 0))
    out.blit(sil, (pad + sombra[0] - 1, pad + sombra[1] - 1))
    out.blit(sil, (pad + sombra[0] + 1, pad + sombra[1] + 1))
    blanco = m.to_surface(setcolor=T.BLANCO + (255,), unsetcolor=(0, 0, 0, 0))
    for dx in range(-borde, borde + 1):
        for dy in range(-borde, borde + 1):
            if dx * dx + dy * dy <= borde * borde + 1:
                out.blit(blanco, (pad + dx, pad + dy))
    out.blit(surf, (pad, pad))
    return out


def poligono_hoja(w, h, semilla=0, irregular=3):
    """Rectángulo con esquinas ligeramente 'cortadas a tijera'."""
    r = random.Random(semilla)
    j = lambda: r.randint(-irregular, irregular)
    return [(0 + abs(j()), 0 + abs(j())), (w - abs(j()), 0 + abs(j())),
            (w - abs(j()), h - abs(j())), (0 + abs(j()), h - abs(j()))]


def hoja(w, h, color=T.CREMA, semilla=0, borde=3, sombra=(3, 5), rayas=None):
    base = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(base, color, poligono_hoja(w, h, semilla))
    if rayas:   # líneas de cuaderno
        for y in range(54, h - 14, 28):
            pygame.draw.line(base, rayas, (16, y), (w - 16, y), 1)
    return recortar(base, borde, sombra)


_cart = {}


def fondo_carton(w=T.W, h=T.H):
    if (w, h) in _cart:
        return _cart[(w, h)]
    s = pygame.Surface((w, h))
    s.fill(T.CARTON)
    r = random.Random(7)
    for _ in range(2600):                    # fibras de cartón
        x, y = r.randint(0, w), r.randint(0, h)
        c = r.choice((T.CARTON_OSC, (200, 160, 112), (176, 134, 90)))
        pygame.draw.line(s, c, (x, y), (x + r.randint(-9, 9), y + r.randint(-2, 2)), 1)
    for y in range(0, h, 4):                 # ondulado de cartón
        pygame.draw.line(s, (180, 138, 92), (0, y), (w, y), 1)
    vig = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(40):
        pygame.draw.rect(vig, (60, 35, 15, 3), (i, i, w - 2 * i, h - 2 * i), 2)
    s.blit(vig, (0, 0))
    _cart[(w, h)] = s
    return s


class Boton:
    def __init__(self, rect, etiqueta, color=T.CREMA, tam=34, activo=True):
        self.rect = pygame.Rect(rect)
        self.etiqueta, self.color, self.tam, self.activo = etiqueta, color, tam, activo
        self._cache = {}

    def _sup(self, arriba):
        k = (self.etiqueta, self.activo, arriba, self.rect.size, self.color)
        if k not in self._cache:
            col = self.color if self.activo else (206, 198, 184)
            if arriba and self.activo:
                col = tuple(min(255, c + 10) for c in col)
            h = hoja(self.rect.w, self.rect.h, col, semilla=hash(self.etiqueta) % 97)
            f = fuente(self.tam, True)
            img = f.render(self.etiqueta, True, T.TINTA if self.activo else T.TINTA_SUAVE)
            h.blit(img, ((h.get_width() - img.get_width()) // 2, (h.get_height() - img.get_height()) // 2))
            self._cache[k] = h
        return self._cache[k]

    def dibujar(self, surf, mouse):
        arriba = self.rect.collidepoint(mouse)
        s = self._sup(arriba)
        off = -3 if (arriba and self.activo) else 0
        surf.blit(s, (self.rect.x - (s.get_width() - self.rect.w) // 2,
                      self.rect.y - (s.get_height() - self.rect.h) // 2 + off))

    def clic(self, pos):
        return self.activo and self.rect.collidepoint(pos)


def barra_tiempo(surf, rect, frac, color=T.DORADO):
    """Tira de papel que se va acortando."""
    r = pygame.Rect(rect)
    pygame.draw.rect(surf, (90, 66, 44), r.inflate(6, 6), border_radius=3)
    pygame.draw.rect(surf, T.CREMA_OSC, r)
    w = max(0, int(r.w * max(0.0, min(1.0, frac))))
    col = color if frac > 0.25 else T.ROJO_T
    pygame.draw.rect(surf, col, (r.x, r.y, w, r.h))
    pygame.draw.rect(surf, T.BLANCO, r, 2)


class Transicion:
    """Pasar de página: la hoja vieja se pliega hacia el lomo (izquierda) revelando la nueva."""
    DURACION = 0.55

    def __init__(self, vieja):
        self.vieja = vieja.copy()
        self.t = 0.0

    @property
    def activa(self):
        return self.t < self.DURACION

    def avanzar(self, dt):
        self.t += dt

    def dibujar(self, surf):
        p = min(1.0, self.t / self.DURACION)
        e = p * p * (3 - 2 * p)
        w = max(1, int(T.W * (1 - e)))
        pag = pygame.transform.smoothscale(self.vieja, (w, T.H))
        sombra = pygame.Surface((46, T.H), pygame.SRCALPHA)
        for x in range(46):
            sombra.fill((40, 25, 10, int(110 * (1 - x / 46) ** 2)), (x, 0, 1, T.H))
        surf.blit(sombra, (w, 0))
        surf.blit(pag, (0, 0))
        pygame.draw.line(surf, T.BLANCO, (w - 1, 0), (w - 1, T.H), 3)
