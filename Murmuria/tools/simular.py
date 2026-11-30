"""Simulador de partidas con bots (Fase 2). Ejemplos:

  python tools/simular.py --ver --seed 3            # una partida con su registro interno
  python tools/simular.py --informes --seed 3       # lo que ve cada jugador cada semana
  python tools/simular.py -n 1000                   # 1000 partidas y estadísticas
  python tools/simular.py -n 1000 --bot-A agresivo --bot-B prudente
"""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from engine.bots import ESTILOS, elegir          # noqa: E402
from engine.creencia import ORDEN_COLOR, color   # noqa: E402
from engine.partida import Partida               # noqa: E402


def jugar(seed, bot_A, bot_B, verbose=False, informes=False):
    p = Partida(seed=seed)
    rng = random.Random(seed + 10_000)           # los bots usan su propio azar
    if informes:
        for j in ("A", "B"):
            _imprimir_informe(p.informe_apertura(j))
    while not p.terminada:
        iA = elegir(bot_A, "A", p.ofertas["A"], rng)
        iB = elegir(bot_B, "B", p.ofertas["B"], rng)
        p.jugar_semana(iA, iB)
        if verbose:
            print(p.registro[-1], "\n")
        if informes and not p.terminada:
            for j in ("A", "B"):
                _imprimir_informe(p.informe(j))
    return p


def _imprimir_informe(inf):
    print(f"--- Informe para {inf.jugador}: {inf.titulo} ---")
    for l in inf.lineas:
        print("  ", l)
    for a in inf.alertas:
        print("  ✨", a)
    print()


def max_rojos(p):
    return sum(1 for n in p.pueblo.nodos.values()
               if any(color(v, p.cfg) == "rojo" for v in n.creencia.values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", type=int, default=0, help="número de partidas para estadísticas")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--bot-A", choices=ESTILOS, default="aleatorio")
    ap.add_argument("--bot-B", choices=ESTILOS, default="aleatorio")
    ap.add_argument("--ver", action="store_true", help="imprime el registro interno")
    ap.add_argument("--informes", action="store_true", help="imprime los informes de A y B")
    a = ap.parse_args()

    if a.n == 0:
        p = jugar(a.seed, a.bot_A, a.bot_B, verbose=a.ver, informes=a.informes)
        f = p.final()
        print("FINAL:", f["ganador"], "gana |", f["crecimiento"], "| patrimonio", f["patrimonio"])
        for l in f["lineas"]:
            print("   ", l)
        return

    gana = {"A": 0, "B": 0}
    crec = {"A": 0.0, "B": 0.0}
    rojos = clientela = dureza = 0.0
    for i in range(a.n):
        p = jugar(a.seed + i, a.bot_A, a.bot_B)
        f = p.final()
        gana[f["ganador"]] += 1
        for j in "AB":
            crec[j] += f["crecimiento"][j]
        rojos += max_rojos(p)
        clientela += p.estado.clientela_B
        dureza += p.estado.dureza_B
    n = a.n
    print(f"{n} partidas | A: {a.bot_A} vs B: {a.bot_B}")
    print(f"  Gana A: {gana['A']/n:.0%}   Gana B: {gana['B']/n:.0%}")
    print(f"  Crecimiento medio  A: {crec['A']/n:+.0%}   B: {crec['B']/n:+.0%}")
    print(f"  Nodos en 🔴 al final (media): {rojos/n:.1f}   Clientela final B: {clientela/n:.0%}   Dureza B: {dureza/n:.1f}")


if __name__ == "__main__":
    main()
