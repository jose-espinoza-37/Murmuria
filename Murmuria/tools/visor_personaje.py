"""Visor de personajes: ver y probar expresiones y animaciones mientras retocas el arte.
  python tools/visor_personaje.py jugador_a            ventana interactiva
  python tools/visor_personaje.py jugador_a --hoja     guarda una hoja de contacto en docs/capturas/ (sin ventana)
Teclas:  1-7 expresiones · ESPACIO habla · S saludar · H hablar(gesto) · C celebrar · F voltear · D ver pivotes
         R recargar arte del disco · +/- zoom · ESC salir"""
import os, sys
if "--hoja" in sys.argv:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import pygame
from visual.recursos import RecursosVisuales
from visual.personaje import validar_rig

ORDEN = ["neutral", "feliz", "molesto", "asustado", "malvado", "triste", "confiado"]


def hoja(rec, id_):
    pygame.init(); pygame.display.set_mode((8, 8))
    p = rec.personaje(id_)
    esc = 0.5
    cel_w, cel_h = 330, 420
    out = pygame.Surface((cel_w * 4, cel_h * 2)); out.fill((188, 146, 98))
    f = pygame.font.Font(None, 30)
    for i, est in enumerate(ORDEN):
        p.poner_estado(est)
        for _ in range(40):                       # deja que la pose se asiente (sin clip: se congela en una fase)
            p.actualizar(1 / 30)
        x, y = (i % 4) * cel_w, (i // 4) * cel_h
        p.dibujar(out, (x + cel_w // 2, y + cel_h - 30), esc)
        out.blit(f.render(est, True, (40, 30, 30)), (x + 10, y + 8))
    ruta = os.path.join(os.path.dirname(__file__), "..", "docs", "capturas", "hoja_%s.png" % id_)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    pygame.image.save(out, ruta)
    print("hoja guardada:", os.path.abspath(ruta))


def interactivo(rec, id_):
    pygame.init()
    pantalla = pygame.display.set_mode((900, 760), pygame.RESIZABLE)
    pygame.display.set_caption("Visor · " + id_)
    reloj, f = pygame.time.Clock(), pygame.font.Font(None, 26)
    p = rec.personaje(id_)
    flip, debug, zoom, hablando = False, False, 0.9, False
    while True:
        dt = reloj.tick(60) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN:
                if pygame.K_1 <= e.key <= pygame.K_7:
                    p.poner_estado(ORDEN[e.key - pygame.K_1])
                elif e.key == pygame.K_SPACE:
                    hablando = not hablando; p.hablar(hablando)
                elif e.key == pygame.K_s: p.accion("saludar")
                elif e.key == pygame.K_h: p.accion("hablar")
                elif e.key == pygame.K_c: p.accion("celebrar")
                elif e.key == pygame.K_f: flip = not flip
                elif e.key == pygame.K_d: debug = not debug
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS): zoom *= 1.1
                elif e.key == pygame.K_MINUS: zoom /= 1.1
                elif e.key == pygame.K_r:
                    rec.recargar(); p = rec.personaje(id_); p.poner_estado("neutral")
        p.actualizar(dt)
        pantalla.fill((188, 146, 98))
        w, h = pantalla.get_size()
        p.dibujar(pantalla, (w // 2, h - 80), zoom, flip)
        if debug and hasattr(p, "rig"):
            pose, _ = p.anim.pose_y_variantes()
            for pid, (x, y, *_r) in p.rig.calcular(pose, -1 if flip else 1).items():
                pygame.draw.circle(pantalla, (255, 0, 80), (int(w // 2 + x * zoom), int(h - 80 + y * zoom)), 4)
        txt = "estado: %s   (1-7 expresiones, ESPACIO habla, S/H/C acciones, F voltear, D pivotes, R recargar)" % p.estado
        pantalla.blit(f.render(txt, True, (30, 20, 20)), (10, 10))
        if rec.faltantes:
            pantalla.blit(f.render("FALTAN: " + rec.faltantes[0][:90], True, (160, 0, 0)), (10, 36))
        pygame.display.flip()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    id_ = args[0] if args else "jugador_a"
    rec = RecursosVisuales()
    pygame.init(); pygame.display.set_mode((8, 8)) if "--hoja" in sys.argv else None
    if "--validar" in sys.argv or "--hoja" in sys.argv:
        pygame.init(); pygame.display.set_mode((8, 8))
        import json
        d = json.load(open(os.path.join(rec.assets, "personajes", id_, "rig.json"), encoding="utf-8"))
        errores = validar_rig(rec, rec.assets / "personajes" / id_, d)
        print("VALIDACIÓN:", "todo bien" if not errores else "\n  - " + "\n  - ".join(errores))
    hoja(rec, id_) if "--hoja" in sys.argv else interactivo(rec, id_)
