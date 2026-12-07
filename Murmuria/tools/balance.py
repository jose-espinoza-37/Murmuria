"""Herramienta de balance (Fase 5).
  python tools/balance.py                          matriz de bots + ritmo + economía
  python tools/balance.py --n 600 --cartas         además: uso y tasa de victoria por carta
  python tools/balance.py --barrer ajuste_coste.B 0 5 10        barre un valor de config.json (ruta con puntos)
  python tools/balance.py --md docs/BALANCE_FASE5.md            guarda el informe en Markdown
"""
import argparse, copy, os, sys, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from engine.config import cargar_config
from engine.partida import Partida
from engine.bots import BotAzar, BotHeuristico, BotExperto, BotPasivo

BOTS = {"azar": BotAzar, "heur": BotHeuristico, "exp": BotExperto, "pasivo": lambda s=None: BotPasivo()}


def poner(cfg, ruta, valor):
    d = cfg
    *k, ult = ruta.split(".")
    for x in k:
        d = d[x]
    d[ult] = type(d[ult])(valor) if not isinstance(d[ult], bool) else valor in ("1", "true", "True")


def jugar(cfg, seed, ba, bb):
    p = Partida(cfg=copy.deepcopy(cfg), seed=seed)
    f = p.jugar({"A": BOTS[ba](seed * 2 + 1), "B": BOTS[bb](seed * 2 + 2)})
    return p, f


def resumen(cfg, ba, bb, n, seed0=1, cartas=None):
    res = {"A": 0, "B": 0, "empate": 0}
    mot, dA, dB, L, rojos = {}, [], [], [], []
    for i in range(n):
        p, f = jugar(cfg, seed0 + i, ba, bb)
        res[f["resultado"]] += 1
        mot[f["motivo"]] = mot.get(f["motivo"], 0) + 1
        dA.append(f["dinero_A"]); dB.append(f["dinero_B"]); L.append(f["L_media"])
        if cartas is not None:
            for (r, j, ids) in p.jugadas:
                for cid in ids:
                    c = cartas.setdefault(cid, [0, 0])
                    c[0] += 1
                    c[1] += (f["resultado"] == j)
    pc = lambda k: 100 * res[k] / n
    return {"A": pc("A"), "B": pc("B"), "E": pc("empate"), "mot": mot, "dA": st.mean(dA), "dB": st.mean(dB), "L": st.mean(L)}


def linea(ba, bb, r):
    q = {k: v for k, v in r["mot"].items() if k != "puntuacion"}
    return "| %-6s | %-6s | %5.1f %% | %5.1f %% | %5.1f %% | %6.0f | %6.0f | %5.1f | %s |" % (
        ba, bb, r["A"], r["B"], r["E"], r["dA"], r["dB"], r["L"], q or "-")


CAB = "| A      | B      | gana A | gana B | empate | caja A | caja B | L̄ fin | quiebras |\n|---|---|---|---|---|---|---|---|---|"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--cartas", action="store_true")
    ap.add_argument("--barrer", nargs="+", metavar=("RUTA", "VALORES"))
    ap.add_argument("--md")
    a = ap.parse_args()
    cfg = cargar_config()
    out = []
    P = lambda s="": (print(s), out.append(s))
    if a.barrer:
        ruta, valores = a.barrer[0], a.barrer[1:]
        P("Barrido de `%s` (experto vs experto, n=%d)\n" % (ruta, a.n)); P(CAB)
        for v in valores:
            c = copy.deepcopy(cfg); poner(c, ruta, v)
            P(linea("exp", "exp", resumen(c, "exp", "exp", a.n)).replace("| exp    | exp    |", "| %s=%s |" % (ruta.split(".")[-1], v), 1))
        return
    P("## Matriz de bots (n=%d por celda)\n" % a.n); P(CAB)
    for ba, bb in (("azar", "azar"), ("exp", "azar"), ("azar", "exp"), ("exp", "exp"), ("pasivo", "exp"), ("exp", "pasivo"), ("heur", "heur")):
        P(linea(ba, bb, resumen(cfg, ba, bb, a.n)))
    if a.cartas:
        cartas = {}
        resumen(cfg, "exp", "exp", a.n, cartas=cartas)
        resumen(cfg, "azar", "azar", a.n, cartas=cartas)
        P("\n## Cartas: veces jugadas y % de victorias del que la jugó (exp-exp + azar-azar)\n")
        P("| carta | jugadas | gana el que la juega |\n|---|---|---|")
        for cid in sorted(cartas, key=lambda x: (x[0], int(x[1:]))):
            n, w = cartas[cid]
            P("| %s | %d | %.0f %% |" % (cid, n, 100 * w / max(1, n)))
    if a.md:
        open(a.md, "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
