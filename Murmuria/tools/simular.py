"""Simulador por consola.
  python tools/simular.py                 -> una partida con registro legible (logs/)
  python tools/simular.py -n 500          -> estadísticas de balance con bots
Opciones: --botA azar|heur  --botB azar|heur  --seed N
"""
import argparse, os, sys, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from engine.partida import Partida
from engine.bots import BotAzar, BotHeuristico
from engine.informes import texto_final

BOTS = {"azar": BotAzar, "heur": BotHeuristico}


def una(seed, ba, bb, verbose=False):
    p = Partida(seed=seed)
    f = p.jugar({"A": BOTS[ba](seed * 2 + 1), "B": BOTS[bb](seed * 2 + 2)})
    return p, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=1)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--botA", default="azar")
    ap.add_argument("--botB", default="azar")
    a = ap.parse_args()
    if a.n == 1:
        p, f = una(a.seed, a.botA, a.botB)
        os.makedirs("logs", exist_ok=True)
        ruta = "logs/partida_%d.txt" % a.seed
        open(ruta, "w", encoding="utf-8").write(p.log.texto())
        print(p.log.texto())
        print("\nA:", texto_final(p, "A"))
        print("B:", texto_final(p, "B"))
        print("\n(registro guardado en %s)" % ruta)
        return
    res = {"A": 0, "B": 0, "empate": 0}
    motivos, Ls, rondas, S = {}, [], [], []
    for i in range(a.n):
        p, f = una(a.seed + i, a.botA, a.botB)
        res[f["resultado"]] += 1
        motivos[f["motivo"]] = motivos.get(f["motivo"], 0) + 1
        Ls.append(f["L_media"]); rondas.append(f["rondas_jugadas"]); S.append(f["S"])
    n = a.n
    print("%d partidas · A=%s B=%s" % (n, a.botA, a.botB))
    print("  gana A %.1f%% · gana B %.1f%% · empate %.1f%%" % tuple(100 * res[k] / n for k in ("A", "B", "empate")))
    print("  motivos:", motivos)
    print("  L̄ final media %.1f · S media %.1f · rondas medias %.2f" % (st.mean(Ls), st.mean(S), st.mean(rondas)))


if __name__ == "__main__":
    main()
