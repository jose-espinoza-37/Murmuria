"""Qué expresión pone cada personaje según el marcador o un suceso. Todo en data/visual/reacciones.json."""


def _tabla(rec):
    return rec.json(rec.data / "reacciones.json", {"marcador": {}, "eventos": {}})


def por_marcador(rec, rol, estado):
    """Expresión según el estado del marcador (1..5) desde la mirada de `rol` ('A' o 'B')."""
    return _tabla(rec).get("marcador", {}).get(str(estado), {}).get(rol, "neutral")


def por_evento(rec, rol, evento):
    """Expresión ante un suceso ('delacion', 'popup', 'victoria'...). None si no hay reacción definida."""
    e = _tabla(rec).get("eventos", {}).get(evento)
    if not e:
        return None
    return e.get(rol) or e.get("*")


def accion_de(rec, evento):
    return _tabla(rec).get("acciones", {}).get(evento)
