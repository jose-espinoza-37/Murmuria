"""Informes por jugador (§2.1, §16.3). Lista blanca de campos: B nunca recibe datos de A."""
from .creencia import color

CAMPOS_A = {"ronda", "marcador", "texto_apertura", "dinero", "compras_ultima", "estado", "habitantes_por_nivel",
            "mentiras", "avisos", "negocios"}
CAMPOS_B = {"ronda", "marcador", "texto_apertura", "dinero", "compras_ultima", "estado", "confianza_media",
            "habitantes_por_confianza", "sintomas", "avisos", "indicios", "negocios"}


def _estado(p, j):
    L = p.L_media()
    banda = "alto" if L >= 55 else "medio" if L >= 35 else "bajo"
    return p.variante("estado:" + j, p.textos["estado"][j][banda])


def generar_informe(p, jugador):
    m, ul = p.mundo, p.ultimo
    neg = p.negocios[jugador]
    inf = {"ronda": m.ronda, "dinero": neg.dinero, "avisos": list(p.avisos[jugador]),
           "estado": _estado(p, jugador),
           "compras_ultima": int(neg.compras_ultima) if ul else 0,
           "texto_apertura": None, "marcador": p.marcador()}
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
                            "texto": p.variante("mentira:" + x["mentira"], p.mentiras[x["mentira"]].get(x["nivel_max"], ""))}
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
            inf["sintomas"] = p.variante("sintomas", p.textos["sintomas_B"]["frio" if frio else "normal"])
        else:
            inf["sintomas"] = None
        if m.cadena == "ayudo" and m.ronda_B11 == m.ronda - 1:
            inf["avisos"].append(p.aviso("iselda_B"))
    assert set(inf) <= (CAMPOS_A if jugador == "A" else CAMPOS_B)
    return inf


def texto_final(p, jugador):
    """titulo = categoría para la UI (victoria|derrota|empate|quiebra); el texto varía según el motivo."""
    f, t = p.final, p.textos["finales"]
    quiebra_mia = f["motivo"] == "quiebra_" + jugador
    if f["resultado"] == "empate":
        titulo, clave = "empate", ("empate_quiebra" if f["motivo"] == "quiebran_ambos" else "empate")
    elif f["resultado"] == jugador:
        titulo, clave = "victoria", ("victoria_quiebra" if f["motivo"].startswith("quiebra") else "victoria")
    else:
        titulo, clave = ("quiebra", "quiebra") if quiebra_mia else ("derrota", "derrota")
    return {"titulo": titulo, "texto": p.variante("final:" + jugador, t[clave]),
            "dinero": f["dinero_A"] if jugador == "A" else f["dinero_B"]}
