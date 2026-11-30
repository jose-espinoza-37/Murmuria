"""La partida: 6 semanas, ofertas de cartas, resolución simultánea, informes y final."""
from __future__ import annotations

import random

from .cartas import CartaOfrecida, cargar_cartas
from .config import cargar_config
from .creencia import EMOJI, color
from .finales import calcular_final
from .generador import ofrecer_cartas
from .informes import generar_informe, informe_apertura
from .modelos import capitalizar, crear_estado, crear_pueblo
from .resolucion import resolver_semana


class Partida:
    def __init__(self, cfg=None, seed=None):
        self.cfg = cfg or cargar_config()
        self.seed = seed
        self.rng = random.Random(seed)
        self.pueblo = crear_pueblo(self.rng)
        self.estado = crear_estado(self.cfg)
        self.catalogo, self.pasivas = {}, {}
        for j in ("A", "B"):
            self.catalogo[j], self.pasivas[j] = cargar_cartas(j)
        self.ofertas = {}
        self.ultimo_resultado = None
        self.registro = []
        self.terminada = False
        self._iniciar_semana()

    # --- semana -----------------------------------------------------------
    def _iniciar_semana(self):
        ids_m = list(self.pueblo.mentiras)
        for j in ("A", "B"):
            self.ofertas[j] = ofrecer_cartas(
                j, self.estado.semana, self.catalogo[j], ids_m, self.cfg, self.rng)

    def _tomar(self, jugador, idx) -> CartaOfrecida:
        if idx is None:                                  # se acabó el tiempo → acción pasiva
            return CartaOfrecida(self.pasivas[jugador], None)
        return self.ofertas[jugador][idx]

    def jugar_semana(self, idx_A, idx_B):
        """idx = posición de la carta elegida (0-2) o None si no eligió a tiempo."""
        if self.terminada:
            raise RuntimeError("La partida ya terminó")
        of_A, of_B = self._tomar("A", idx_A), self._tomar("B", idx_B)
        res = resolver_semana(self.pueblo, self.estado, self.cfg, of_A, of_B)
        self.ultimo_resultado = res
        self._anotar(res, of_A, of_B)
        self.estado.semana += 1
        if self.estado.semana > self.cfg["semanas_total"]:
            self.terminada = True
        else:
            self._iniciar_semana()
        return res

    # --- lo que ve cada jugador -------------------------------------------
    def informe(self, jugador: str):
        return generar_informe(self, jugador)

    def informe_apertura(self, jugador: str):
        return informe_apertura(jugador)

    def ofertas_de(self, jugador: str) -> list:
        return [o.a_dict(self.pueblo.mentiras) for o in self.ofertas[jugador]]

    def final(self) -> dict:
        return calcular_final(self.estado, self.cfg)

    # --- registro interno (solo desarrollo; formato §15) ---------------------
    def _anotar(self, res, of_A, of_B):
        p, e, cfg = self.pueblo, self.estado, self.cfg
        L = [f"[Semana {res.semana}]"]
        sufijo = lambda o: f" (mentira: {p.mentiras[o.mentira_id].nombre})" if o.mentira_id else ""
        L.append(f"A eligió: {of_A.carta.nombre}{sufijo(of_A)}")
        L.append(f"B eligió: {of_B.carta.nombre}")
        L.append("Resolución:")
        for nid in p.nodos:
            for mid in sorted(set(res.creencia_antes[nid]) | set(res.creencia_despues[nid])):
                va = res.creencia_antes[nid].get(mid, 0.0)
                vd = res.creencia_despues[nid].get(mid, 0.0)
                if abs(vd - va) >= 0.5:
                    L.append(f"  - {p.nodos[nid].nombre} [{mid}]: {va:.0f} → {vd:.0f} {EMOJI[color(vd, cfg)]}")
        L.append(f"  - clientela B: {res.clientela_antes:.2f} → {res.clientela_despues:.2f} (daño por mentiras {res.dano_clientela:.3f})")
        conf = sum(n.confianza_B for n in p.nodos.values()) / len(p.nodos)
        L.append(f"  - dureza(B): {e.dureza_B:.0f} | confianza media(B): {conf:.0f}")
        L.append(f"Estado oculto: caja A = {e.dinero_A:.0f} | caja B = {e.dinero_B:.0f} | clientela B = {e.clientela_B:.0%}")
        self.registro.append("\n".join(L))
