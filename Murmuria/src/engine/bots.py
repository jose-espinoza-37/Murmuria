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
