"""Genera el arte PROVISIONAL de los personajes (cada pieza por separado dentro de un atlas) + su rig.json.
Sirve para ver el sistema funcionando; tu arte lo reemplaza siguiendo docs/ASSETS.md.
   python tools/generar_assets.py            # crea assets/personajes/jugador_a y jugador_b + efectos de prueba
"""
import json, math, os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SS = 4                                                   # supersampling para bordes suaves

TINTA = (38, 28, 32)
VERDE, VERDE_OSC, VERDE_CLARO = (96, 160, 86), (56, 110, 64), (156, 202, 112)
ORO, ORO_OSC, ROJO = (228, 176, 54), (170, 120, 30), (204, 46, 54)
NEGRO, BLANCO, CREMA = (46, 38, 52), (252, 250, 242), (238, 228, 196)
AMARILLO, ROSA, BOTA = (246, 224, 84), (226, 120, 130), (116, 70, 42)
PIEL, PIEL_OSC = (196, 138, 98), (160, 104, 72)


class L:
    """Lienzo que dibuja en alta resolución y se reduce al final."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.s = pygame.Surface((w * SS, h * SS), pygame.SRCALPHA)

    def P(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def R(self, r):
        return pygame.Rect(r[0] * SS, r[1] * SS, r[2] * SS, r[3] * SS)

    def poly(self, c, pts, borde=TINTA, bw=2.2):
        pygame.draw.polygon(self.s, c, self.P(pts))
        if borde:
            pygame.draw.polygon(self.s, borde, self.P(pts), max(1, int(bw * SS)))

    def elip(self, c, r, borde=TINTA, bw=2.2):
        pygame.draw.ellipse(self.s, c, self.R(r))
        if borde:
            pygame.draw.ellipse(self.s, borde, self.R(r), max(1, int(bw * SS)))

    def circ(self, c, p, r, borde=TINTA, bw=2.0):
        pygame.draw.circle(self.s, c, (p[0] * SS, p[1] * SS), r * SS)
        if borde:
            pygame.draw.circle(self.s, borde, (p[0] * SS, p[1] * SS), r * SS, max(1, int(bw * SS)))

    def rect(self, c, r, borde=TINTA, bw=2.0, rad=0):
        pygame.draw.rect(self.s, c, self.R(r), border_radius=int(rad * SS))
        if borde:
            pygame.draw.rect(self.s, borde, self.R(r), max(1, int(bw * SS)), border_radius=int(rad * SS))

    def linea(self, c, a, b, w=3):
        pygame.draw.line(self.s, c, (a[0] * SS, a[1] * SS), (b[0] * SS, b[1] * SS), max(1, int(w * SS)))

    def poli(self, c, pts, w=3):
        p = self.P(pts)
        pygame.draw.lines(self.s, c, False, p, max(1, int(w * SS)))
        for q in p:                                                       # puntas redondeadas
            pygame.draw.circle(self.s, c, q, max(1, int(w * SS / 2)))

    def arco(self, c, r, a0, a1, w=3):
        pygame.draw.arc(self.s, c, self.R(r), math.radians(a0), math.radians(a1), max(1, int(w * SS)))

    def fin(self):
        return pygame.transform.smoothscale(self.s, (self.w, self.h))


def curva(p0, p1, alto, n=14):
    """Puntos de una parábola entre p0 y p1 (alto>0 = abulta hacia abajo)."""
    return [(p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n +
             alto * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]


def dientes(l, y, xs, largo, ancho=7, abajo=True, c=BLANCO):
    for x in xs:
        d = 1 if abajo else -1
        l.poly(c, [(x - ancho / 2, y), (x + ancho / 2, y), (x, y + d * largo)], borde=TINTA, bw=1.2)


# =============================================================== OJOS / CEJAS / BOCAS
def ojos(estilo):
    """Par de ojos (128x44). estilo: 'croc' (pupila vertical) o 'humano'."""
    cro = estilo == "croc"
    esc, iris, pup = ((AMARILLO, AMARILLO, TINTA) if cro else (BLANCO, (96, 62, 40), TINTA))
    out = {}

    def ojo(l, cx, cy, modo, lado):          # lado: -1 ojo izquierdo, +1 derecho
        def globo(w, h, pr=None):
            l.elip(esc, (cx - w / 2, cy - h / 2, w, h))
            if cro:
                l.elip(pup, (cx - (pr or 4), cy - h / 2 + 3, (pr or 4) * 2, h - 6), borde=None)
            else:
                l.circ(iris, (cx, cy + 1), (pr or 6) + 3, borde=None)
                l.circ(pup, (cx, cy + 1), (pr or 6) - 1, borde=None)
        if modo == "abiertos":
            globo(34, 28)
        elif modo == "muy_abiertos":
            globo(42, 38, 3 if cro else 3)
        elif modo == "cerrados":
            l.poli(TINTA, curva((cx - 16, cy), (cx + 16, cy), 6), 3.2)
        elif modo == "felices":
            l.arco(TINTA, (cx - 16, cy - 8, 32, 26), 15, 165, 3.6)
        elif modo in ("molestos", "tristes", "malvados", "confiados"):
            if modo == "malvados":
                l.elip(esc, (cx - 18, cy - 8, 36, 16))
                if cro:
                    l.elip(pup, (cx - 2.5, cy - 7, 5, 14), borde=None)
                else:
                    l.circ(pup, (cx, cy), 4, borde=None)
            else:
                globo(34, 28, 4 if modo == "tristes" else None)
            tapa = VERDE if cro else PIEL
            if modo == "molestos":
                a, b = (cy - 8, cy + 4)                                    # exterior arriba, interior abajo
                pts = [(cx - 20, cy - 20), (cx + 20, cy - 20), (cx + 20, b if lado < 0 else a), (cx - 20, a if lado < 0 else b)]
            elif modo == "tristes":
                a, b = (cy + 4, cy - 8)                                    # exterior abajo, interior arriba
                pts = [(cx - 20, cy - 20), (cx + 20, cy - 20), (cx + 20, b if lado < 0 else a), (cx - 20, a if lado < 0 else b)]
            elif modo == "malvados":
                pts = [(cx - 20, cy - 20), (cx + 20, cy - 20), (cx + 20, cy - 2 if lado < 0 else cy - 9),
                       (cx - 20, cy - 9 if lado < 0 else cy - 2)]
            else:                                                          # confiados: párpado plano a media altura
                pts = [(cx - 20, cy - 20), (cx + 20, cy - 20), (cx + 20, cy - 3), (cx - 20, cy - 3)]
            l.poly(tapa, pts, borde=None)
            l.linea(TINTA, pts[3], pts[2], 3)
    for modo in ("abiertos", "muy_abiertos", "cerrados", "felices", "molestos", "tristes", "malvados", "confiados"):
        l = L(128, 44)
        ojo(l, 26, 22, modo, -1)
        ojo(l, 102, 22, modo, +1)
        out[modo] = l.fin()
    return out


def cejas(color):
    out = {}

    def ceja(l, cx, cy, modo, lado):
        def seg(a, b):
            l.poli(color, [(cx - 18, cy + a), (cx, cy + (a + b) / 2 - 4), (cx + 18, cy + b)], 7)
        if modo == "neutras":
            seg(2, 2)
        elif modo == "enojadas":
            seg(-6, 7) if lado < 0 else seg(7, -6)
        elif modo == "tristes":
            seg(6, -7) if lado < 0 else seg(-7, 6)
        elif modo == "alzadas":
            seg(-2, -2); l.poli(color, [(cx - 18, cy - 4), (cx, cy - 12), (cx + 18, cy - 4)], 7) if False else None
        elif modo == "malvadas":
            seg(-8, 8) if lado < 0 else seg(8, -8)
        elif modo == "confiadas":
            seg(0, 0) if lado < 0 else seg(-9, -9)
    for modo in ("neutras", "enojadas", "tristes", "alzadas", "malvadas", "confiadas"):
        l = L(140, 30)
        ceja(l, 32, 15, modo, -1)
        ceja(l, 108, 15, modo, +1)
        if modo == "alzadas":
            l = L(140, 30)
            for cx in (32, 108):
                l.poli(color, [(cx - 18, 8), (cx, 1), (cx + 18, 8)], 7)
        out[modo] = l.fin()
    return out


def bocas(estilo):
    cro = estilo == "croc"
    out, W, H = {}, 110, 56
    interior = (126, 26, 38)

    def linea(l, pts, w=4):
        l.poli(TINTA, pts, w)
    for modo in ("neutra", "sonrisa", "risa", "triste", "miedo", "malvada", "molesta", "habla"):
        l = L(W, H)
        if modo == "neutra":
            linea(l, [(14, 28), (96, 28)])
            if cro:
                dientes(l, 28, (28, 50, 72), 8); dientes(l, 29, (38, 62, 84), 6, abajo=False)
        elif modo == "sonrisa":
            pts = curva((12, 22), (98, 22), 12)
            linea(l, pts)
            if cro:
                dientes(l, 28, (30, 48, 66, 82), 7)
        elif modo == "risa":
            sup = curva((10, 20), (100, 20), 2)
            inf = curva((100, 20), (10, 20), 30)
            l.poly(interior, sup + inf)
            l.elip(ROSA, (34, 38, 42, 16), borde=None)
            if cro:
                dientes(l, 22, (22, 40, 58, 76, 90), 10)
            else:
                l.rect(BLANCO, (20, 21, 70, 9), borde=TINTA, bw=1.4)
            l.poli(TINTA, sup, 3.4)
        elif modo == "triste":
            linea(l, curva((14, 36), (96, 36), -12))
            if cro:
                dientes(l, 26, (36, 56, 76), 6)
        elif modo == "miedo":
            l.elip(interior, (34, 12, 42, 34))
            if cro:
                dientes(l, 15, (42, 52, 62, 72), 8, ancho=6)
        elif modo == "malvada":
            sup = curva((4, 16), (106, 16), 6)
            inf = curva((106, 16), (4, 16), 34)
            l.poly(interior, sup + inf)
            if cro:
                dientes(l, 20, tuple(range(14, 100, 11)), 12, ancho=9)
                dientes(l, 44, tuple(range(20, 96, 15)), 10, ancho=9, abajo=False)
            else:
                l.rect(BLANCO, (14, 18, 82, 11), borde=TINTA, bw=1.4)
            l.poli(TINTA, sup, 3.4)
        elif modo == "molesta":
            l.rect(BLANCO, (16, 20, 78, 17), rad=3)
            for x in range(26, 90, 10):
                l.linea(TINTA, (x, 20), (x, 37), 1.6)
            l.linea(TINTA, (16, 28.5), (94, 28.5), 1.6)
        else:                                                             # habla
            sup = curva((18, 18), (92, 18), 2)
            inf = curva((92, 18), (18, 18), 26)
            l.poly(interior, sup + inf)
            if cro:
                dientes(l, 20, (30, 46, 62, 78), 8)
            else:
                l.rect(BLANCO, (28, 19, 54, 8), borde=TINTA, bw=1.2)
        out[modo] = l.fin()
    return out


# =============================================================== PIEZAS: COCODRILO (A)
def croc_cabeza():
    l = L(160, 144)
    l.elip(VERDE, (14, 26, 132, 100))
    for cx in (44, 116):
        l.circ(VERDE, (cx, 46), 24)
    for x in (66, 80, 94):
        l.poly(VERDE_OSC, [(x - 6, 27), (x, 14), (x + 6, 27)], bw=1.6)
    l.rect(VERDE_CLARO, (26, 64, 108, 78), rad=34)                       # hocico largo y plano
    l.linea(VERDE_OSC, (40, 78), (120, 78), 2)
    for cx in (58, 102):
        l.circ(VERDE_CLARO, (cx, 74), 9)
        l.elip(TINTA, (cx - 4, 72, 8, 5), borde=None)
    for p in ((22, 96), (30, 112), (138, 96), (130, 112), (36, 56), (124, 56)):
        l.circ(VERDE_OSC, p, 3, borde=None)
    return l.fin()


def croc_torso():
    l = L(128, 128)
    l.poly(NEGRO, [(10, 20), (64, 12), (118, 20), (122, 126), (6, 126)])
    l.poly(BLANCO, [(46, 14), (82, 14), (64, 68)], bw=1.6)
    l.poli(ORO, [(10, 22), (44, 18), (62, 72)], 3)
    l.poli(ORO, [(118, 22), (84, 18), (66, 72)], 3)
    l.poly(ROJO, [(64, 28), (44, 18), (44, 40)], bw=1.6)
    l.poly(ROJO, [(64, 28), (84, 18), (84, 40)], bw=1.6)
    l.circ(ROJO, (64, 28), 6, bw=1.6)
    for y in (82, 98):
        l.circ(ORO, (64, y), 5, borde=ORO_OSC, bw=1.6)
    for cx in (28, 100):
        l.circ(ORO, (cx, 62), 8, borde=ORO_OSC, bw=1.6); l.circ(ROJO, (cx, 62), 3, borde=None)
        l.poli(ORO, [(cx - 12, 82), (cx, 76), (cx + 12, 82)], 2.4)
    l.rect((120, 72, 44), (6, 108, 116, 16), rad=2)
    l.rect(ORO, (54, 106, 20, 20), borde=ORO_OSC, bw=2, rad=3)
    return l.fin()


def croc_serape():
    l = L(64, 96)
    franjas = [ROJO, BLANCO, VERDE_OSC, ORO, (30, 140, 150), ROJO]
    l.poly((250, 240, 230), [(4, 6), (60, 6), (62, 84), (2, 84)])
    h = 78 / len(franjas)
    for i, c in enumerate(franjas):
        pygame.draw.polygon(l.s, c, l.P([(3, 8 + i * h), (61, 8 + i * h), (61.5, 8 + (i + 1) * h), (2.5, 8 + (i + 1) * h)]))
    for i in range(1, len(franjas)):
        l.poli(TINTA, [(3, 8 + i * h), (16, 8 + i * h - 5), (32, 8 + i * h), (48, 8 + i * h - 5), (61, 8 + i * h)], 1.6)
    pygame.draw.polygon(l.s, TINTA, l.P([(4, 6), (60, 6), (62, 84), (2, 84)]), int(2.2 * SS))
    for x in range(6, 60, 6):
        l.linea(ROJO, (x, 84), (x, 94), 2.4)
    return l.fin()


def croc_brazo():
    l = L(40, 112)
    l.poly(NEGRO, [(8, 6), (32, 6), (35, 64), (5, 64)])
    l.rect(ORO, (4, 54, 32, 12), borde=ORO_OSC, bw=1.6)
    l.poli(ORO, [(10, 14), (20, 22), (30, 14)], 2)
    l.poly(VERDE, [(8, 66), (32, 66), (36, 96), (4, 96)])
    for x in (8, 20, 32):
        l.poly(BLANCO, [(x - 5, 94), (x + 5, 94), (x, 110)], bw=1.6)
    return l.fin()


def croc_pierna():
    l = L(48, 94)
    l.poly(NEGRO, [(7, 6), (41, 6), (43, 64), (5, 64)])
    l.linea(ORO, (24, 8), (24, 64), 3)
    for y in (16, 30, 44, 56):
        l.circ(ORO, (24, y), 2.8, borde=None)
    l.poly(BOTA, [(5, 62), (43, 62), (46, 90), (2, 90)])
    l.rect(TINTA, (2, 86, 44, 6), borde=None)
    l.circ((210, 210, 214), (4, 80), 5, bw=1.6)
    l.circ((210, 210, 214), (44, 80), 5, bw=1.6)
    return l.fin()


def croc_cola():
    l = L(120, 60)
    l.poly(VERDE, [(4, 14), (60, 8), (114, 30), (60, 52), (4, 48)])
    l.poly(VERDE_CLARO, [(6, 38), (60, 40), (110, 31), (60, 52), (4, 48)], borde=None)
    for x in (20, 40, 60, 80, 98):
        l.poly(VERDE_OSC, [(x - 6, 12 + (x - 20) * 0.15), (x, 0 + (x - 20) * 0.22), (x + 6, 14 + (x - 20) * 0.15)], bw=1.6)
    return l.fin()


def croc_sombrero():
    l = L(224, 104)
    l.elip(NEGRO, (4, 64, 216, 38))
    l.elip((70, 60, 74), (14, 66, 196, 22), borde=None)
    l.poli(ORO, curva((14, 80), (210, 80), 12), 3)
    l.poly(NEGRO, [(64, 76), (72, 22), (94, 8), (130, 8), (152, 22), (160, 76)])
    l.poly(ORO, [(66, 58), (158, 58), (160, 74), (64, 74)], borde=ORO_OSC, bw=1.6)
    for x in range(72, 154, 14):
        l.circ(ROJO, (x, 66), 4, borde=None)
    l.poli(ORO, [(86, 40), (100, 30), (112, 40), (124, 30), (138, 40)], 2.6)
    return l.fin()


def croc_bigote():
    l = L(100, 28)
    for lado in (-1, 1):
        cx = 50
        pts = [(cx + lado * 4, 10), (cx + lado * 22, 14), (cx + lado * 38, 8), (cx + lado * 46, 16)]
        l.poli(TINTA, pts, 5)
    return l.fin()


# =============================================================== PIEZAS: COMERCIANTE (B)
def hum_cabeza():
    l = L(160, 144)
    for cx in (16, 144):
        l.circ(PIEL, (cx, 76), 13)
    l.elip(PIEL, (22, 8, 116, 128))
    l.circ(PIEL_OSC, (80, 88), 10, borde=None)
    l.elip((70, 46, 32), (24, 8, 112, 44), borde=None)                       # pelo bajo el sombrero
    l.poly(PIEL, [(30, 70), (130, 70), (116, 130), (44, 130)], borde=None)
    for cx in (50, 110):
        l.elip((220, 150, 130), (cx - 12, 92, 24, 14), borde=None)           # mejillas
    return l.fin()


def hum_torso():
    l = L(128, 128)
    l.poly(CREMA, [(10, 20), (64, 12), (118, 20), (122, 126), (6, 126)])
    l.poly((88, 134, 96), [(10, 20), (44, 14), (58, 126), (6, 126)])
    l.poly((88, 134, 96), [(118, 20), (84, 14), (70, 126), (122, 126)])
    l.poly(BLANCO, [(32, 56), (96, 56), (100, 126), (28, 126)])
    l.linea(ROJO, (32, 58), (96, 58), 4); l.linea(ROJO, (28, 124), (100, 124), 4)
    for cx in (28, 100):
        l.circ(ORO, (cx, 34), 4, borde=ORO_OSC, bw=1.4)
    l.poly((60, 60, 70), [(52, 74), (76, 74), (76, 96), (52, 96)], bw=1.6)       # bolsillo
    l.rect((120, 72, 44), (6, 108, 116, 8), borde=None)
    return l.fin()


def hum_serape():                                                               # paliacate (pañuelo rojo)
    l = L(64, 56)
    l.poly(ROJO, [(2, 4), (62, 4), (32, 54)])
    for x, y in ((14, 14), (32, 12), (50, 14), (24, 26), (40, 26), (32, 38)):
        l.circ(BLANCO, (x, y), 2.4, borde=None)
    return l.fin()


def hum_brazo():
    l = L(40, 112)
    l.poly(CREMA, [(8, 6), (32, 6), (35, 62), (5, 62)])
    l.rect(ROJO, (4, 54, 32, 10), borde=None)
    l.poly(PIEL, [(9, 64), (31, 64), (34, 100), (6, 100)])
    for x in (10, 17, 24, 31):
        l.linea(PIEL_OSC, (x, 96), (x, 106), 5)
    return l.fin()


def hum_pierna():
    l = L(48, 94)
    l.poly((120, 90, 66), [(7, 6), (41, 6), (43, 70), (5, 70)])
    l.poly(PIEL, [(8, 70), (40, 70), (42, 82), (6, 82)], borde=None)
    l.poly((190, 150, 96), [(3, 78), (45, 78), (47, 90), (1, 90)])
    for y in (82, 86):
        l.linea(BOTA, (6, y), (42, y), 2)
    return l.fin()


def hum_sombrero():
    l = L(224, 104)
    l.elip((226, 196, 118), (4, 64, 216, 38))
    l.elip((190, 156, 84), (14, 70, 196, 20), borde=None)
    l.poly((226, 196, 118), [(66, 76), (72, 24), (92, 10), (132, 10), (152, 24), (158, 76)])
    l.rect((230, 120, 40), (66, 56, 92, 14), borde=None)
    for x in range(76, 154, 12):
        l.linea((170, 130, 70), (x, 12), (x - 4, 56), 1.4)
    return l.fin()


def hum_bigote():
    l = L(100, 28)
    for lado in (-1, 1):
        l.poly((50, 34, 28), [(50, 8), (50 + lado * 38, 6), (50 + lado * 46, 18), (50 + lado * 24, 16), (50, 14)], bw=1.6)
    return l.fin()


# =============================================================== EMPAQUETADO + rig.json
def empaquetar(piezas, ancho=1024):
    """Coloca todas las superficies en un atlas (estantes). piezas: [(clave, surf)] -> (atlas, {clave: rect})."""
    x = y = fila = 0
    rects, cola = {}, []
    for clave, s in piezas:
        w, h = s.get_size()
        if x + w + 4 > ancho:
            x, y, fila = 0, y + fila + 4, 0
        rects[clave] = [x + 2, y + 2, w, h]
        cola.append((s, (x + 2, y + 2)))
        x += w + 4
        fila = max(fila, h + 4)
    atlas = pygame.Surface((ancho, y + fila + 4), pygame.SRCALPHA)
    for s, p in cola:
        atlas.blit(s, p)
    return atlas, rects


def es_arte_propio(carpeta):
    """True si la carpeta ya tiene un rig.json que NO fue creado por este generador (es arte tuyo)."""
    ruta = os.path.join(carpeta, "rig.json")
    if not os.path.exists(ruta):
        return False
    try:
        with open(ruta, encoding="utf-8") as f:
            return not json.load(f).get("generado", False)
    except (OSError, ValueError):
        return True


def personaje(carpeta, id_, nombre, comp):
    """comp: dict con las superficies y la geometría de cada parte."""
    piezas = []
    for pid, d in comp["partes"].items():
        for var, surf in d["imagenes"].items():
            piezas.append(((pid, var), surf))
    atlas, rects = empaquetar(piezas)
    os.makedirs(carpeta, exist_ok=True)
    pygame.image.save(atlas, os.path.join(carpeta, "atlas.png"))
    partes = []
    for pid, d in comp["partes"].items():
        partes.append({
            "id": pid, "padre": d.get("padre"), "pos": d["pos"], "z": d["z"], "pivote": d["pivote"],
            "defecto": d.get("defecto") or next(iter(d["imagenes"])),
            "imagenes": {var: {"atlas": "atlas.png", "rect": rects[(pid, var)]} for var in d["imagenes"]}})
    datos = {"id": id_, "nombre": nombre, "generado": True, "borde": 2, "alto_ref": comp["alto_ref"], "ancho_ref": comp["ancho_ref"],
             "sombra": comp.get("sombra", [120, 24]), "partes": partes}
    with open(os.path.join(carpeta, "rig.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    return atlas.get_size()


def comp_croc():
    brazo = croc_brazo(); pierna = croc_pierna()
    return {"alto_ref": 400, "ancho_ref": 250, "sombra": [130, 26], "partes": {
        "cola":       {"padre": None, "pos": [46, -70], "z": 0, "pivote": [8, 30], "imagenes": {"normal": croc_cola()}},
        "pierna_izq": {"padre": None, "pos": [-26, -88], "z": 1, "pivote": [24, 8], "imagenes": {"normal": pierna}},
        "pierna_der": {"padre": None, "pos": [26, -88], "z": 1, "pivote": [24, 8], "imagenes": {"normal": pierna}},
        "torso":      {"padre": None, "pos": [0, -84], "z": 3, "pivote": [64, 124], "imagenes": {"normal": croc_torso()}},
        "serape":     {"padre": "torso", "pos": [-54, -118], "z": 4, "pivote": [32, 6], "imagenes": {"normal": croc_serape()}},
        "brazo_der":  {"padre": "torso", "pos": [62, -112], "z": 5, "pivote": [20, 10], "imagenes": {"normal": brazo}},
        "brazo_izq":  {"padre": "torso", "pos": [-62, -112], "z": 5.2, "pivote": [20, 10], "imagenes": {"normal": brazo}},
        "cabeza":     {"padre": "torso", "pos": [0, -118], "z": 6, "pivote": [80, 134], "imagenes": {"normal": croc_cabeza()}},
        "ojos":       {"padre": "cabeza", "pos": [0, -88], "z": 7, "pivote": [64, 22], "imagenes": ojos("croc"), "defecto": "abiertos"},
        "boca":       {"padre": "cabeza", "pos": [0, -26], "z": 7, "pivote": [55, 28], "imagenes": bocas("croc"), "defecto": "neutra"},
        "bigote":     {"padre": "cabeza", "pos": [0, -46], "z": 7.5, "pivote": [50, 14], "imagenes": {"normal": croc_bigote()}},
        "cejas":      {"padre": "cabeza", "pos": [0, -104], "z": 8, "pivote": [70, 15], "imagenes": cejas(VERDE_OSC), "defecto": "neutras"},
        "sombrero":   {"padre": "cabeza", "pos": [0, -126], "z": 9, "pivote": [112, 84], "imagenes": {"normal": croc_sombrero()}},
    }}


def comp_humano():
    brazo = hum_brazo(); pierna = hum_pierna()
    return {"alto_ref": 380, "ancho_ref": 200, "sombra": [110, 24], "partes": {
        "pierna_izq": {"padre": None, "pos": [-26, -88], "z": 1, "pivote": [24, 8], "imagenes": {"normal": pierna}},
        "pierna_der": {"padre": None, "pos": [26, -88], "z": 1, "pivote": [24, 8], "imagenes": {"normal": pierna}},
        "torso":      {"padre": None, "pos": [0, -84], "z": 3, "pivote": [64, 124], "imagenes": {"normal": hum_torso()}},
        "serape":     {"padre": "torso", "pos": [0, -118], "z": 4, "pivote": [32, 4], "imagenes": {"normal": hum_serape()}},
        "brazo_der":  {"padre": "torso", "pos": [62, -112], "z": 5, "pivote": [20, 10], "imagenes": {"normal": brazo}},
        "brazo_izq":  {"padre": "torso", "pos": [-62, -112], "z": 5.2, "pivote": [20, 10], "imagenes": {"normal": brazo}},
        "cabeza":     {"padre": "torso", "pos": [0, -118], "z": 6, "pivote": [80, 134], "imagenes": {"normal": hum_cabeza()}},
        "ojos":       {"padre": "cabeza", "pos": [0, -64], "z": 7, "pivote": [64, 22], "imagenes": ojos("humano"), "defecto": "abiertos"},
        "boca":       {"padre": "cabeza", "pos": [0, -22], "z": 7, "pivote": [55, 28], "imagenes": bocas("humano"), "defecto": "neutra"},
        "bigote":     {"padre": "cabeza", "pos": [0, -38], "z": 7.5, "pivote": [50, 14], "imagenes": {"normal": hum_bigote()}},
        "cejas":      {"padre": "cabeza", "pos": [0, -84], "z": 8, "pivote": [70, 15], "imagenes": cejas((60, 44, 30)), "defecto": "neutras"},
        "sombrero":   {"padre": "cabeza", "pos": [0, -110], "z": 9, "pivote": [112, 84], "imagenes": {"normal": hum_sombrero()}},
    }}


# =============================================================== efectos de prueba (se pueden borrar)
def efecto_rayo(ruta, n=6, w=160, h=36):
    tira = pygame.Surface((w * n, h), pygame.SRCALPHA)
    import random
    for i in range(n):
        r = random.Random(i)
        l = L(w, h)
        pts = [(2, h / 2)]
        x = 2
        while x < w - 8:
            x += r.randint(14, 24)
            pts.append((min(x, w - 2), h / 2 + r.randint(-11, 11)))
        pts.append((w - 2, h / 2))
        l.poli((176, 44, 44), pts, 7)
        l.poli((255, 244, 160), pts, 3)
        tira.blit(l.fin(), (i * w, 0))
    pygame.image.save(tira, ruta)


def main():
    pygame.init()
    pygame.display.set_mode((8, 8))
    base = os.path.join(RAIZ, "assets", "personajes")
    forzar = "--forzar" in sys.argv
    for id_, nombre, fabrica in (("jugador_a", "Don Aurelio (cocodrilo charro)", comp_croc),
                                 ("jugador_b", "Comerciante (provisional)", comp_humano)):
        carpeta = os.path.join(base, id_)
        if es_arte_propio(carpeta) and not forzar:
            print("%s: SE RESPETA tu arte (su rig.json no lo creó este generador). Usa --forzar para sobrescribir." % id_)
            continue
        tam = personaje(carpeta, id_, nombre, fabrica())
        print("%s -> atlas %dx%d" % (id_, *tam))
    ruta_rayo = os.path.join(RAIZ, "assets", "efectos", "rayo_mentira.png")
    os.makedirs(os.path.dirname(ruta_rayo), exist_ok=True)
    if not os.path.exists(ruta_rayo) or forzar:
        efecto_rayo(ruta_rayo)
        print("efecto de prueba: rayo_mentira.png")
    else:
        print("rayo_mentira.png ya existe: se respeta")


if __name__ == "__main__":
    main()
