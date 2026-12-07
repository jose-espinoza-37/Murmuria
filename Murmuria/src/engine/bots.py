"""Bots (política de elección). Interfaz: elegir(partida, jugador, ofertas) y responder(partida, popup)."""
import random


class BotAzar:
    def __init__(self, seed=None, p_paga=0.5):
        self.r = random.Random(seed)
        self.p_paga = p_paga

    def elegir(self, p, j, ofertas):
        ok = [o for o in ofertas if o.puede]
        if not ok:
            return None
        esp = [o for o in ok if o.especial]
        norm = [o for o in ok if not o.especial]
        if esp and norm and self.r.random() < 0.5:
            for n in self.r.sample(norm, len(norm)):
                if n.coste + esp[0].coste <= p.negocios[j].dinero:
                    return [n.id, esp[0].id]
        return [self.r.choice(ok).id]

    def responder(self, p, popup):
        return self.r.random() < self.p_paga


class BotHeuristico(BotAzar):
    """A prefiere mentiras; B prefiere cartas buenas y desmentir. Ambos pagan al inspector si pueden."""
    PREF_A = {"mentira": 3, "especial": 4, "apoyo": 2, "evidencia": 1}
    PREF_B = {"buena": 3, "media": 2, "cadena": 3, "especial": 4, "traicion": 1, "sucia": 1}

    def elegir(self, p, j, ofertas):
        ok = [o for o in ofertas if o.puede]
        if not ok:
            return None
        pref = self.PREF_A if j == "A" else self.PREF_B
        ok.sort(key=lambda o: (-pref.get(o.carta["tipo"], 0), self.r.random()))
        esp = [o for o in ok if o.especial]
        norm = [o for o in ok if not o.especial]
        if esp and norm and norm[0].coste + esp[0].coste <= p.negocios[j].dinero:
            return [norm[0].id, esp[0].id]
        return [ok[0].id]

    def responder(self, p, popup):
        return True


class BotPasivo:
    """Nunca juega cartas (línea base: ¿qué pasa si alguien no hace nada?)."""
    def elegir(self, p, j, ofertas):
        return None

    def responder(self, p, popup):
        return True


class BotExperto(BotAzar):
    """Juega con criterio simple: puntúa cada carta según el estado del pueblo y deja una reserva de dinero.
    No es perfecto: sirve para medir el balance con jugadores 'razonables'."""
    RESERVA = {"A": 130, "B": 80}

    def _valor(self, p, j, o):
        c, m = o.carta["id"], p.mundo
        L = [h.L for h in p.habitantes]
        n55, n30 = sum(x >= 55 for x in L), sum(x >= 30 for x in L)
        Lm = sum(L) / len(L)
        usos = lambda canal: m.usos.get(canal, 0)
        if j == "A":
            v = {"A1": 8 - 4 * (usos("chismosa") >= 2), "A2": 8 - 4 * (usos("barbero") >= 2),
                 "A3": 10 - 4 * (usos("boticario") >= 2), "A4": 3, "A5": 4, "A6": 2,
                 "A7": 9 if n55 >= 2 else 2, "A8": 6 if m.D_A >= 6 else 0,
                 "A9": 7 if Lm > 45 else 3, "A10": 7 if Lm < 50 else 3,
                 "A11": 9 if m.A_delatado else 0, "A12": 20}[c]
            if m.A_delatado and c in ("A1", "A2", "A3"):
                v -= 3
        else:
            v = {"B1": 7, "B2": 6, "B3": 8 if n30 >= 3 else 3, "B4": 9,
                 "B5": 7 if n30 >= 3 else 1, "B6": 5 if m.indicios_B < 2 else 1,
                 "B7": 10, "B8": 3, "B9": 3, "B10": 6, "B11": 7, "B12": 20}[c]
            if c in ("B8", "B9") and p.negocios["B"].dinero < 150:
                v += 4
        return v - o.coste * 0.04

    def elegir(self, p, j, ofertas):
        caja = p.negocios[j].dinero
        res = self.RESERVA[j]
        ok = [o for o in ofertas if o.puede and o.coste <= max(0, caja - res)] or \
             [o for o in ofertas if o.puede and o.coste == min(x.coste for x in ofertas if x.puede)][:1]
        if not ok:
            return None
        norm = sorted([o for o in ok if not o.especial], key=lambda o: -self._valor(p, j, o))
        esp = [o for o in ok if o.especial]
        if esp and (not norm or norm[0].coste + esp[0].coste <= max(caja - res, 0) + 40):
            if norm and norm[0].coste + esp[0].coste <= caja:
                return [norm[0].id, esp[0].id]
            return [esp[0].id]
        return [norm[0].id] if norm else None

    def responder(self, p, popup):
        return True
