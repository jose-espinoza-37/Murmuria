"""Indicador de quién va ganando: barra de 6 fichas (siempre suman 6) con las caritas de A y B."""
import pygame

from ui import papel as P
from ui import tema as T

COLOR_A = (96, 150, 90)       # verde cocodrilo
COLOR_B = (226, 164, 60)      # dorado comerciante
NOMBRES = {1: "Empate", 2: "A va un poco por delante", 3: "A domina", 4: "B va un poco por delante", 5: "B domina"}


class MarcadorVisual:
    def __init__(self):
        self.a = 3.0                       # posición animada de la frontera (0..6)

    def actualizar(self, dt, marc):
        objetivo = float(marc["A"])
        self.a += (objetivo - self.a) * min(1.0, dt * 6.0)

    def dibujar(self, s, rect, marc, icono_a=None, icono_b=None):
        r = pygame.Rect(rect)
        s.blit(P.hoja(r.w, r.h, T.CREMA, semilla=77, borde=2, sombra=(2, 3)), (r.x - 4, r.y - 4))
        ic = r.h - 6
        bar = pygame.Rect(r.x + ic + 6, r.y + 6, r.w - 2 * (ic + 6), r.h - 12)
        for img, x in ((icono_a, r.x + 2), (icono_b, r.right - ic - 2)):
            if img is not None:
                k = min(ic / img.get_width(), ic / img.get_height())
                im = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
                s.blit(im, im.get_rect(center=(x + ic // 2, r.centery)))
        corte = bar.x + bar.w * self.a / 6.0
        pygame.draw.rect(s, COLOR_A, (bar.x, bar.y, corte - bar.x, bar.h))
        pygame.draw.rect(s, COLOR_B, (corte, bar.y, bar.right - corte, bar.h))
        for i in range(1, 6):                                     # separaciones de las 6 fichas
            x = bar.x + bar.w * i / 6.0
            pygame.draw.line(s, T.CREMA, (x, bar.y), (x, bar.bottom), 2)
        pygame.draw.rect(s, T.BLANCO, bar, 2)
        pygame.draw.polygon(s, T.TINTA, [(corte - 6, bar.y - 5), (corte + 6, bar.y - 5), (corte, bar.y + 2)])
        f = P.fuente(24, True)
        for txt, x in ((str(marc["A"]), bar.x + 10), (str(marc["B"]), bar.right - 22)):
            s.blit(f.render(txt, True, T.BLANCO), (x, bar.centery - f.get_height() // 2 + 1))
