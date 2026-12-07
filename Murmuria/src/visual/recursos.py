"""Gestor de recursos visuales: carga imágenes/JSON con caché y NUNCA rompe el juego si falta algo.
Todo lo que falte queda anotado en `faltantes` (el visor y las pruebas lo muestran)."""
import json
from pathlib import Path

import pygame

RAIZ = Path(__file__).resolve().parents[2]
ASSETS = RAIZ / "assets"
DATA_VISUAL = RAIZ / "data" / "visual"


def _convertir(s):
    """convert_alpha solo si ya hay ventana (en herramientas sin ventana se deja tal cual)."""
    try:
        if pygame.display.get_init() and pygame.display.get_surface() is not None:
            return s.convert_alpha()
    except pygame.error:
        pass
    return s


class RecursosVisuales:
    def __init__(self, assets=None, data=None):
        self.assets = Path(assets) if assets else ASSETS
        self.data = Path(data) if data else DATA_VISUAL
        self.faltantes = []
        self._img, self._json, self._pers, self._efectos = {}, {}, {}, {}
        self._anim = None

    # ------------------------------------------------------------------ básicos
    def _falta(self, ruta, motivo="no existe"):
        txt = "%s (%s)" % (ruta, motivo)
        if txt not in self.faltantes:
            self.faltantes.append(txt)

    def json(self, ruta, defecto=None):
        ruta = Path(ruta)
        if ruta not in self._json:
            try:
                self._json[ruta] = json.loads(ruta.read_text(encoding="utf-8"))
            except FileNotFoundError:
                self._falta(ruta)
                self._json[ruta] = defecto
            except ValueError as e:
                self._falta(ruta, "JSON inválido: %s" % e)
                self._json[ruta] = defecto
        return self._json[ruta]

    def imagen(self, ruta):
        """Devuelve la Surface o None si no existe / no se puede leer."""
        ruta = Path(ruta)
        if ruta not in self._img:
            try:
                self._img[ruta] = _convertir(pygame.image.load(str(ruta)))
            except (FileNotFoundError, pygame.error):
                self._falta(ruta)
                self._img[ruta] = None
        return self._img[ruta]

    def recargar(self):
        """Vuelve a leer todo del disco (útil mientras retocas el arte)."""
        self._img.clear(); self._json.clear(); self._pers.clear(); self._efectos.clear()
        self._anim = None
        self.faltantes = []

    # ------------------------------------------------------------------ animaciones compartidas
    @property
    def animaciones(self):
        if self._anim is None:
            self._anim = self.json(self.data / "animaciones.json", {"estados": {}, "clips": {}})
        return self._anim

    # ------------------------------------------------------------------ personajes y efectos
    def personaje(self, id_, semilla=0):
        """Un Personaje NUEVO (con su propio reloj). Si el arte falta, devuelve uno de reserva."""
        from .personaje import Personaje, PersonajeReserva
        carpeta = self.assets / "personajes" / id_
        rig = self.json(carpeta / "rig.json")
        try:
            if rig is None:
                raise ValueError("sin rig.json")
            return Personaje(self, carpeta, rig, semilla)
        except (ValueError, KeyError, pygame.error) as e:
            self._falta(carpeta, "personaje de reserva (%s)" % e)
            return PersonajeReserva(id_, semilla)

    def efecto(self, nombre):
        """Efecto animado por nombre (o None si aún no tienes ese arte: la UI usa su dibujo de reserva)."""
        from .efectos import Efecto
        if nombre not in self._efectos:
            defs = self.json(self.data / "efectos.json", {})
            d = (defs or {}).get(nombre)
            self._efectos[nombre] = Efecto.cargar(self, nombre, d) if d else None
        return self._efectos[nombre]
