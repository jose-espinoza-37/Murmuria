"""Informes por jugador (§2.1, §16.3). Lista blanca de campos: B nunca recibe datos de A."""
from .creencia import color

CAMPOS_A = {"ronda", "texto_apertura", "dinero", "compras_ultima", "estado", "habitantes_por_nivel",
            "mentiras", "avisos", "negocios"}
CAMPOS_B = {"ronda", "texto_apertura", "dinero", "compras_ultima", "estado", "confianza_media",
            "habitantes_por_confianza", "sintomas", "avisos", "indicios", "negocios"}


def _estado(p, j):
    t = p.textos["estado"][j]
    pool = t["alto"] if p.L_media() >= 51 else t["bajo"]
    return p.rng_texto(pool)


def generar_informe(p, jugador):
    m, ul = p.mundo, p.ultimo
    neg = p.negocios[jugador]
    inf = {"ronda": m.ronda, "dinero": neg.dinero, "avisos": list(p.avisos[jugador]),
           "estado": _estado(p, jugador),
           "compras_ultima": int(neg.compras_ultima) if ul else 0,
           "texto_apertura": None}
    if m.ronda == 1:
        inf["texto_apertura"] = p.textos["apertura"][jugador].format(nombre_B=p.nombre_B)
    from .pueblo import estado_visual
    inf["negocios"] = {n.nombre: estado_visual(n, p.cfg) for n in p.negocios.values()
                       if n.rol == "NPC" or n.id == jugador}
    um = p.cfg["umbrales_color"]
    if jugador == "A":
        niv = {"sin_influencia": 0, "amarillo": 0, "naranja": 0, "rojo": 0}
        for h in p.habitantes:
            niv[color(h.L, um)] += 1
        inf["habitantes_por_nivel"] = niv
        inf["mentiras"] = [{"nombre": p.mentiras[x["mentira"]]["nombre"], "nivel": x["nivel_max"],
                            "alcanzados": x["alcanzados"],
                            "texto": p.mentiras[x["mentira"]].get(x["nivel_max"])}
                           for x in (ul["mentiras"] if ul else [])]
    else:
        T = [h.T for h in p.habitantes]
        inf["confianza_media"] = round(sum(T) / len(T))
        inf["habitantes_por_confianza"] = {"confiados": sum(t >= 70 for t in T),
                                           "neutrales": sum(40 <= t < 70 for t in T),
                                           "desconfiados": sum(t < 40 for t in T)}
        inf["indicios"] = m.indicios_B
        if ul:
            base = neg.compras_base
            frio = neg.compras_ultima < 0.7 * base
            inf["sintomas"] = p.textos["sintomas_B"]["frio" if frio else "normal"]
        else:
            inf["sintomas"] = None
        if m.cadena == "ayudo" and m.ronda_B11 == m.ronda - 1:
            inf["avisos"].append(p.textos["avisos"]["iselda_B"])
    assert set(inf) <= (CAMPOS_A if jugador == "A" else CAMPOS_B)
    return inf


def texto_final(p, jugador):
    f, t = p.final, p.textos["finales"]
    if f["resultado"] == "empate":
        k = "empate"
    elif f["resultado"] == jugador:
        k = "victoria"
    else:
        k = "quiebra" if f["motivo"].startswith("quiebra") and (
            (jugador == "A" and f["motivo"] == "quiebra_A") or (jugador == "B" and f["motivo"] == "quiebra_B")) \
            else "derrota"
    return {"titulo": k, "texto": p.rng_texto(t[k]),
            "dinero": f["dinero_A"] if jugador == "A" else f["dinero_B"]}
