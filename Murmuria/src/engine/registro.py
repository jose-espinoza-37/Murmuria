"""Registro interno en texto (lo ve el desarrollador, nunca un jugador)."""

class Registro:
    def __init__(self):
        self.lineas = []

    def add(self, txt=""):
        self.lineas.append(txt)

    def texto(self):
        return "\n".join(self.lineas)
