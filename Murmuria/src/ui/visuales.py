"""Sprites generados en código (placeholders de papel recortado hasta la Fase 6)."""
import math
import pygame
from . import tema as T
from . import papel as P

_cache = {}


def _cached(clave, fn):
    if clave not in _cache:
        _cache[clave] = fn()
    return _cache[clave]


def figura(genero):
    """Habitante recortado (H camisa azul / M vestido terracota)."""
    def mk():
        s = pygame.Surface((46, 76), pygame.SRCALPHA)
        piel = (238, 204, 164)
        if genero == "H":
            pygame.draw.polygon(s, (74, 112, 172), [(10, 28), (36, 28), (42, 72), (4, 72)])
            pygame.draw.rect(s, (60, 48, 70), (11, 62, 10, 12))
            pygame.draw.rect(s, (60, 48, 70), (25, 62, 10, 12))
        else:
            pygame.draw.polygon(s, (204, 104, 82), [(14, 28), (32, 28), (44, 72), (2, 72)])
        pygame.draw.circle(s, piel, (23, 16), 13)
        pygame.draw.circle(s, (70, 50, 36) if genero == "H" else (120, 70, 40), (23, 11), 13, draw_top_left=True,
                           draw_top_right=True)
        pygame.draw.circle(s, T.TINTA, (18, 17), 1)
        pygame.draw.circle(s, T.TINTA, (28, 17), 1)
        if genero == "M":
            pygame.draw.polygon(s, (120, 70, 40), [(9, 14), (13, 34), (6, 30)])
            pygame.draw.polygon(s, (120, 70, 40), [(37, 14), (33, 34), (40, 30)])
        return P.recortar(s, 3, (2, 4))
    return _cached(("fig", genero), mk)


def disco(color, r=(30, 12)):
    def mk():
        s = pygame.Surface((r[0] * 2 + 8, r[1] * 2 + 8), pygame.SRCALPHA)
        pygame.draw.ellipse(s, color, (4, 4, r[0] * 2, r[1] * 2))
        pygame.draw.ellipse(s, T.BLANCO, (4, 4, r[0] * 2, r[1] * 2), 2)
        return s
    return _cached(("disco", color, r), mk)


def puesto(nombre, estado, tuyo=False, misterio=False):
    """Casita de cartulina con toldo. El color del toldo = estado (§15)."""
    def mk():
        w, h = 176, 112
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        col = T.ESTADO_PUESTO.get(estado, (160, 160, 160))
        if misterio:
            col = (170, 160, 150)
        pygame.draw.rect(s, T.CREMA if estado != "cerrado" else (200, 192, 180), (6, 36, w - 12, h - 38))
        pygame.draw.rect(s, T.CREMA_OSC, (6, h - 14, w - 12, 12))
        n = 8
        for i in range(n):                   # toldo a rayas
            x0 = 2 + i * (w - 4) // n
            x1 = 2 + (i + 1) * (w - 4) // n
            c = col if i % 2 == 0 else tuple(min(255, v + 45) for v in col)
            pygame.draw.polygon(s, c, [(x0, 6), (x1, 6), (x1 + 2, 38), (x0 - 2, 38)])
        pygame.draw.polygon(s, col, [(2, 6), (w - 2, 6), (w - 12, 0), (12, 0)])
        f = P.fuente(24, True)
        txt = "???" if misterio else nombre
        while f.size(txt)[0] > w - 24 and len(txt) > 4:
            txt = txt[:-2]
        img = f.render(txt, True, T.TINTA)
        s.blit(img, ((w - img.get_width()) // 2, 52))
        if estado == "cerrado":
            pygame.draw.line(s, T.ROJO_T, (14, 44), (w - 14, h - 12), 5)
            pygame.draw.line(s, T.ROJO_T, (w - 14, 44), (14, h - 12), 5)
        elif not misterio:                  # cajitas de mercancía según estado
            n_caj = {"excelente": 5, "bueno": 4, "regular": 3, "malo": 2, "critico": 1}.get(estado, 0)
            for i in range(n_caj):
                pygame.draw.rect(s, (196, 150, 92), (22 + i * 28, 82, 22, 16))
                pygame.draw.rect(s, T.BLANCO, (22 + i * 28, 82, 22, 16), 1)
        if tuyo:
            pygame.draw.polygon(s, T.DORADO, [(w - 30, 38), (w - 8, 38), (w - 8, 62), (w - 19, 54), (w - 30, 62)])
        return P.recortar(s, 3, (3, 5))
    return _cached(("puesto", nombre, estado, tuyo, misterio), mk)


def carta(of, mentira_txt, caja, w=262, h=392):
    """Carta de papel con su texto. `of` es una Oferta del motor."""
    c = of.carta
    clave = ("carta", c["id"], of.coste, mentira_txt, w, h)

    def mk():
        esp = bool(c.get("especial"))
        base = P.hoja(w, h, (252, 232, 170) if esp else T.CREMA, semilla=sum(map(ord, c["id"])))
        pad = (base.get_width() - w) // 2
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        nombre_t, col = T.TIPO_CARTA.get("especial" if esp else c["tipo"], (c["tipo"], (150, 150, 150)))
        pygame.draw.rect(s, col, (14, 12, w - 28, 26))
        img = P.fuente(22, True).render(nombre_t.upper(), True, T.BLANCO)
        s.blit(img, ((w - img.get_width()) // 2, 16))
        y = 48
        y += P.texto(s, c["nombre"], P.fuente(28, True), T.TINTA, (16, y), w - 32)
        y += 4
        pygame.draw.line(s, T.TINTA_SUAVE, (16, y), (w - 16, y), 1)
        y += 6
        y += P.texto(s, c["texto"], P.fuente(21), T.TINTA_SUAVE, (16, y), w - 32, interlineado=0.95) + 4
        # recuadro de efecto
        f = P.fuente(22, True)
        lineas = P.wrap(c["efecto"], f, w - 44)
        alto = len(lineas) * 21 + 10
        pygame.draw.rect(s, T.CREMA_OSC if not esp else (244, 214, 140), (12, y, w - 24, alto), border_radius=4)
        pygame.draw.rect(s, T.TINTA_SUAVE, (12, y, w - 24, alto), 1, border_radius=4)
        for i, ln in enumerate(lineas):
            s.blit(f.render(ln, True, T.TINTA), (20, y + 5 + i * 21))
        y += alto + 4
        if mentira_txt:
            P.texto(s, "Rumor: " + mentira_txt, P.fuente(21, True), (170, 60, 50), (16, y), w - 32); y += 22
        if c.get("riesgo"):
            P.texto(s, "Riesgo: " + c["riesgo"], P.fuente(20, True), (170, 60, 50), (16, y), w - 32)
        pygame.draw.circle(s, T.DORADO, (46, h - 34), 24)
        pygame.draw.circle(s, T.BLANCO, (46, h - 34), 24, 2)
        num = P.fuente(34, True).render(str(of.coste), True, T.TINTA)
        s.blit(num, (46 - num.get_width() // 2, h - 34 - num.get_height() // 2))
        if of.coste == 0:
            P.texto(s, "gratis", P.fuente(22), T.TINTA_SUAVE, (78, h - 44))
        base.blit(s, (pad, pad))
        return base
    return _cached(clave, mk)


def apagar(surf):
    """Carta no seleccionable: se oscurece/entibia conservando la transparencia."""
    s = surf.copy()
    s.fill((165, 158, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return s
