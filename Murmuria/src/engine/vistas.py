"""Datos que un jugador puede recibir (serializables a JSON). Los usan la partida local y el servidor."""
from .informes import generar_informe, texto_final

CAMPOS_CARTA = ("id", "nombre", "tipo", "texto", "efecto", "riesgo", "especial")


def oferta_a_dict(p, o):
    """Una oferta SIN los efectos internos: solo lo que se muestra en la carta."""
    carta = {k: o.carta[k] for k in CAMPOS_CARTA if k in o.carta}
    ment = None
    for e in o.carta["efectos"]:
        if e["efecto"] == "sembrar":
            m = o.mentira if e["mentira"] == "@auto" else e["mentira"]
            ment = p.mentiras[m]["nombre"]
    return {"id": o.id, "coste": o.coste, "puede": o.puede, "especial": o.especial,
            "carta": carta, "mentira_txt": ment}


def ofertas_de(p, jugador):
    return [oferta_a_dict(p, o) for o in p.ronda.ofertas[jugador]]


def final_de(p, jugador):
    f = p.final
    return {"yo": texto_final(p, jugador), "resultado": f["resultado"], "motivo": f["motivo"],
            "gana": "empate" if f["resultado"] == "empate" else ("yo" if f["resultado"] == jugador else "rival"),
            "dinero_A": f["dinero_A"], "dinero_B": f["dinero_B"], "S": f["S"],
            "L_media": f["L_media"], "nombre_B": p.nombre_B, "rondas": f["rondas_jugadas"]}


def consejos_de(p, jugador):
    return p.textos["consejos"] + p.textos.get("consejos_" + jugador, [])


def datos_inicio(p, jugador):
    c = p.cfg
    return {"rol": jugador, "nombre_B": p.nombre_B, "rondas": c["rondas"],
            "tiempo_eleccion": c["tiempo_eleccion_s"], "popup": c["popup_s"],
            "minimapa": c["minimapa_s"], "consejos": consejos_de(p, jugador)}


def negocios_de(p, jugador):
    return generar_informe(p, jugador)["negocios"]


# ---- mensajes completos tal como viajan por la red (el servidor los envía; las pruebas los validan)
def msg_start(p, rol):
    return dict(datos_inicio(p, rol), t="START")


def msg_ronda(p, rol):
    return {"t": "RONDA", "r": p.mundo.ronda, "informe": generar_informe(p, rol), "ofertas": ofertas_de(p, rol)}


def msg_resultado(p, rol):
    return {"t": "RESULTADO", "r": p.mundo.ronda, "vista": p.vista_minimapa(rol), "negocios": negocios_de(p, rol)}


def msg_final(p, rol):
    return {"t": "FINAL", "final": final_de(p, rol)}
