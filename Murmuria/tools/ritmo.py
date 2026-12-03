"""Mide el ritmo de una campaña fuerte de A con B pasivo (§3: unos 2-3 rojos por ronda)."""
import os, sys, statistics as st
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from engine.config import cargar_config
from engine.partida import Partida
from engine.modelos import Oferta
from engine.cartas import permitida, calcular_coste


def medir(cfg, n=300):
    rojos = [[] for _ in range(6)]; Lm = [[] for _ in range(6)]
    for s in range(n):
        p = Partida(cfg=cfg, seed=s); orden = ["A3", "A1", "A2"]
        while p.iniciar_ronda():
            for cid in orden:
                c = next(c for c in p.cartas["A"] if c["id"] == cid)
                if permitida(p, c):
                    o = Oferta(c, calcular_coste(p, c, p.rng), "robo")
                    if o.coste <= p.negocios["A"].dinero:
                        p.ronda.ofertas["A"].insert(0, o); p.elegir("A", [cid]); orden.append(orden.pop(0)); break
            p.pasiva("B"); p.resolver()
            r = p.mundo.ronda - 1
            rojos[r].append(p.ultimo["niveles"]["rojo"]); Lm[r].append(p.ultimo["Lmed_final"])
    return [(st.mean(a), st.mean(b)) for a, b in zip(rojos, Lm) if a]


if __name__ == "__main__":
    cfg = cargar_config()
    if len(sys.argv) > 1:
        cfg["conexion_mult"] = float(sys.argv[1])
    for i, (r, l) in enumerate(medir(cfg)):
        print("ronda %d: rojos %.2f · L̄ %.1f" % (i + 1, r, l))
