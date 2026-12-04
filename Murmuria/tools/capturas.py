"""Recorre una partida SIN ventana y guarda capturas de cada escena en docs/capturas/.
  python tools/capturas.py [A|B] [seed]"""
import os, sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import pygame
from ui.app import App
from ui import escenas as E

rol = sys.argv[1] if len(sys.argv) > 1 else "B"
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 3
out = os.path.join(os.path.dirname(__file__), "..", "docs", "capturas"); os.makedirs(out, exist_ok=True)
app = App(bot="heur", seed=seed, headless=True)
n = [0]


def avanzar(seg, paso=0.05):
    for _ in range(int(seg / paso)):
        app.paso(paso)


def foto(nombre):
    n[0] += 1
    pygame.image.save(app.pantalla, os.path.join(out, "%s_%02d_%s.png" % (rol, n[0], nombre)))


avanzar(0.3); foto("menu")
app.nueva_partida(rol); avanzar(1.0); foto("informe")
def tecla(k):
    app.paso(0.01, [pygame.event.Event(pygame.KEYDOWN, key=k)])


for ronda in range(1, 7):
    assert isinstance(app.escena, E.Informe), type(app.escena)
    if ronda == 3:
        foto("informe_r3")
    tecla(pygame.K_RETURN)
    avanzar(0.9)
    esc = app.escena
    assert isinstance(esc, E.Eleccion), type(esc)
    avanzar(0.8)
    if ronda in (1, 4):
        foto("eleccion_r%d" % ronda)
    ok = [i for i in range(len(esc.ofs)) if esc.asequible(i)]
    esc.alternar(ok[0] if ronda != 4 or len(ok) < 2 else ok[1]); esc.confirmar()
    avanzar(1.7)
    if isinstance(app.escena, E.Popup):
        foto("popup"); app.escena._resp(True); avanzar(1.0)
    avanzar(5.5)
    if ronda in (1, 3):
        foto("minimapa_r%d" % ronda)
    avanzar(5.5)
    foto("minimapa_fin_r%d" % ronda) if ronda == 1 else None
    app.escena.saltar(); avanzar(0.2)
    app.escena.siguiente(); avanzar(1.2)
    if isinstance(app.escena, E.Final):
        break
foto("final")
print("capturas en", os.path.abspath(out), "-", n[0], "imágenes")
