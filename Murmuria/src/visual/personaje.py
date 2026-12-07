"""Un personaje listo para usar en la UI: rig + animador + dibujo + icono de cabeza."""
import math
from pathlib import Path

import pygame

from .animacion import Animador, validar
from .rig import Imagen, Parte, Rig, con_borde


def _leer_imagen(rec, carpeta, ref):
    """ref = {"archivo": "partes/cabeza.png"}  o  {"atlas": "atlas.png", "rect": [x, y, w, h]}."""
    if "atlas" in ref:
        atlas = rec.imagen(carpeta / ref["atlas"])
        if atlas is None:
            raise ValueError("falta el atlas %s" % ref["atlas"])
        x, y, w, h = ref["rect"]
        if x < 0 or y < 0 or x + w > atlas.get_width() or y + h > atlas.get_height():
            raise ValueError("el recorte %s se sale del atlas (%dx%d)" % (ref["rect"], *atlas.get_size()))
        return atlas.subsurface((x, y, w, h)).copy()
    s = rec.imagen(carpeta / ref["archivo"])
    if s is None:
        raise ValueError("falta la imagen %s" % ref["archivo"])
    return s


def construir_rig(rec, carpeta, d):
    borde = d.get("borde", 2)
    partes = []
    for pd in d["partes"]:
        imgs = {}
        for nombre, ref in pd["imagenes"].items():
            surf = _leer_imagen(rec, carpeta, ref)
            piv = ref.get("pivote") or pd["pivote"]
            surf, piv = con_borde(surf, piv, borde)
            imgs[nombre] = Imagen(surf, piv)
        defecto = pd.get("defecto") or next(iter(imgs))
        partes.append(Parte(pd["id"], pd.get("padre"), pd["pos"], pd.get("z", 0), imgs, defecto))
    return Rig(partes, d.get("alto_ref", 300), d.get("ancho_ref", 200), tuple(d.get("sombra", (110, 22))))


def anim_del_personaje(rec, d):
    """Animaciones compartidas + las propias del personaje (si las trae) fusionadas."""
    base = rec.animaciones
    anim = {"estados": dict(base.get("estados", {})), "clips": dict(base.get("clips", {}))}
    for k in ("estados", "clips"):
        anim[k].update(d.get(k, {}))
    return anim


def validar_rig(rec, carpeta, d):
    """Lista de problemas del rig (vacía = todo bien). La usan las pruebas y el visor."""
    err = []
    try:
        rig = construir_rig(rec, Path(carpeta), d)
    except (ValueError, KeyError) as e:
        return ["rig: %s" % e]
    variantes = {i: set(p.imagenes) for i, p in rig.partes.items()}
    err += validar(anim_del_personaje(rec, d), set(rig.partes), variantes)
    return err


class Personaje:
    def __init__(self, rec, carpeta, d, semilla=0):
        self.id, self.nombre = d.get("id", Path(carpeta).name), d.get("nombre", "")
        self.rig = construir_rig(rec, Path(carpeta), d)
        anim = anim_del_personaje(rec, d)
        errores = validar(anim, set(self.rig.partes), {i: set(p.imagenes) for i, p in self.rig.partes.items()})
        if errores:
            raise ValueError("; ".join(errores[:3]))
        self.anim = Animador(anim, semilla)
        self._icono = {}

    # ---- control (API para la UI)
    @property
    def estados(self):
        return list(self.anim.estados)

    @property
    def acciones(self):
        return [c for c in self.anim.clips if c != "idle"]

    @property
    def estado(self):
        return self.anim.estado

    def poner_estado(self, nombre, duracion=None):
        return self.anim.poner_estado(nombre, duracion)

    def accion(self, nombre):
        return self.anim.accion(nombre)

    def hablar(self, on=True):
        self.anim.hablar(on)

    def actualizar(self, dt):
        self.anim.actualizar(dt)

    # ---- dibujo
    def dibujar(self, destino, pos, escala=1.0, flip=False, sombra=True):
        pose, var = self.anim.pose_y_variantes()
        self.rig.dibujar(destino, pos, escala, pose, var, flip, sombra=sombra)

    def altura(self, escala=1.0):
        return self.rig.alto_ref * escala

    def icono(self, tam=44):
        """Cabeza para marcadores y marcos (se reconstruye si cambia la expresión)."""
        pose, var = self.anim.pose_y_variantes()
        clave = (tam, tuple(sorted(var.items())))
        if clave not in self._icono:
            if len(self._icono) > 40:
                self._icono.clear()
            lienzo = pygame.Surface((tam * 3, tam * 3), pygame.SRCALPHA)
            cabeza = [i for i in self.rig.partes if i in ("cabeza", "ojos", "cejas", "boca", "bigote", "sombrero")]
            esc = tam / max(1.0, self.rig.ancho_ref * 0.55)
            self.rig.dibujar(lienzo, (tam * 1.5, tam * 1.9), esc, {}, var, False, solo=set(cabeza),
                             ancla="cabeza", sombra=False)
            r = lienzo.get_bounding_rect()
            self._icono[clave] = lienzo.subsurface(r).copy() if r.w and r.h else lienzo
        return self._icono[clave]


class PersonajeReserva:
    """Si no hay arte todavía: monigote de papel que respira. Misma interfaz que Personaje."""
    estados = ["neutral"]
    acciones = []

    def __init__(self, id_, semilla=0):
        self.id, self.nombre, self.t = id_, "reserva", 0.0
        self.estado = "neutral"

    def poner_estado(self, nombre, duracion=None):
        return False

    def accion(self, nombre):
        return False

    def hablar(self, on=True):
        pass

    def actualizar(self, dt):
        self.t += dt

    def altura(self, escala=1.0):
        return 150 * escala

    def dibujar(self, destino, pos, escala=1.0, flip=False, sombra=True):
        from ui import visuales as V
        f = V.figura("H" if self.id.endswith("a") else "M")
        k = 2.4 * escala
        img = pygame.transform.rotozoom(f, math.sin(self.t * 2) * 2, k)
        destino.blit(img, img.get_rect(midbottom=(pos[0], pos[1])))

    def icono(self, tam=44):
        from ui import visuales as V
        f = V.figura("H")
        return pygame.transform.smoothscale(f.subsurface((0, 0, f.get_width(), f.get_height() // 2)), (tam, tam))
