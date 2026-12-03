"""Creencia, colores y propagación temporal dentro del minimapa (§6, §7.4-7.5, §10, §11)."""
import heapq
from dataclasses import dataclass
from typing import Optional

SIN, AMARILLO, NARANJA, ROJO = 0, 1, 2, 3
NOMBRES = {SIN: "sin_influencia", AMARILLO: "amarillo", NARANJA: "naranja", ROJO: "rojo"}


def nivel(L, umbrales=(30, 55, 80)):
    if L >= umbrales[2]:
        return ROJO
    if L >= umbrales[1]:
        return NARANJA
    if L >= umbrales[0]:
        return AMARILLO
    return SIN


def color(L, umbrales=(30, 55, 80)):
    return NOMBRES[nivel(L, umbrales)]


@dataclass
class Siembra:
    uid: str
    mentira: str
    canal: str
    n_receptores: int
    genero: Optional[str]
    base_directa: float      # F * M * (1-rho) * (1-D_A/100) * (0.6 si delatado)


def base_directa(F, mult, rho, D_A, delatado, cfg):
    b = F * mult * (1 - rho) * (1 - D_A / cfg["mentiras"]["D_A_div"])
    if delatado:
        b *= cfg["mentiras"]["delacion_mult"]
    return b


def propagar(habitantes, siembras, cfg, rng):
    """Simula el minimapa con tiempo propio. Modifica h.Lm / h.estado_mentira.
    Devuelve la lista de eventos (para animar y para el registro)."""
    pc, T = cfg["propagacion"], cfg["minimapa_s"]
    vent, viaje = cfg["ventana_espera_s"], pc["viaje_s"]
    um = cfg["umbrales_color"]
    por_id = {h.id: h for h in habitantes}
    for h in habitantes:
        h.Lm, h.estado_mentira = {}, {}
    eventos, heap, seq = [], [], [0]

    def push(t, tipo, hid, uid, base=0.0, directo=False, origen=None):
        heapq.heappush(heap, (t, seq[0], tipo, hid, uid, base, directo, origen))
        seq[0] += 1

    for s in siembras:
        elegibles = [h for h in habitantes if s.genero is None or h.genero == s.genero]
        for i, h in enumerate(rng.sample(elegibles, min(s.n_receptores, len(elegibles)))):
            push(pc["contacto_inicial_s"] + i * pc["escalonado_s"], "contacto",
                 h.id, s.uid, s.base_directa, True, s.canal)

    while heap:
        t, _, tipo, hid, uid, base, directo, origen = heapq.heappop(heap)
        if t > T:
            break
        h = por_id[hid]
        if tipo == "contacto":
            st = h.estado_mentira.get(uid)
            if st == "cerrado":
                eventos.append({"t": round(t, 2), "tipo": "ignorado", "a": hid, "mentira": uid})
                continue
            Lcur = min(100, h.L + h.L_mentira())
            usa_susc = directo or pc["susc_en_propagacion"]
            gan = base * (1 + Lcur / pc["susc_div"]) if usa_susc else base
            n0 = nivel(Lcur, um)
            h.Lm[uid] = h.Lm.get(uid, 0.0) + gan
            if st is None:
                h.estado_mentira[uid] = "abierto"
                push(t + vent, "cierre", hid, uid)
            n1 = nivel(min(100, h.L + h.L_mentira()), um)
            eventos.append({"t": round(t, 2), "tipo": "contacto", "de": origen, "a": hid,
                            "mentira": uid, "delta": round(gan, 1), "nivel": NOMBRES[n1],
                            "sube": n1 > n0})
        else:  # cierre de ventana
            h.estado_mentira[uid] = "cerrado"
            Lm = h.Lm.get(uid, 0.0)
            tx = Lm >= pc["umbral_transmitir"]
            eventos.append({"t": round(t, 2), "tipo": "cierre", "a": hid, "mentira": uid,
                            "Lm": round(Lm, 1), "transmite": tx})
            if tx:
                for j, w in h.vecinos:
                    if por_id[j].estado_mentira.get(uid) != "cerrado":
                        push(t + viaje, "contacto", j, uid, pc["factor"] * Lm * w, False, hid)
    return eventos
