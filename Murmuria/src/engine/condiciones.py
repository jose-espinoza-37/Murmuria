"""Condiciones nombradas de las cartas (registro). Cada una: f(partida) -> bool."""

def _npc_vivos(p):
    return [n for n in p.negocios.values() if n.rol == "NPC" and n.activo]

REGISTRO = {
    "hay_L_ge_55": lambda p: any(h.L >= 55 for h in p.habitantes),
    "hay_L_ge_30": lambda p: any(h.L >= 30 for h in p.habitantes),
    "D_A_ge_6": lambda p: p.mundo.D_A >= 6,
    "A_delatado": lambda p: p.mundo.A_delatado,
    "casi_empate": lambda p: p.casi_empate(),
    "npc_hombre_vivo": lambda p: any(n.genero == "H" for n in _npc_vivos(p)),
    "golpe_no_usado": lambda p: not p.mundo.golpe_usado,
    "dos_indicios_no_usado": lambda p: p.mundo.indicios_B >= 2 and not p.mundo.B_uso_inspector,
    "npc_no_iselda_vivo": lambda p: any(n.id != "Iselda" for n in _npc_vivos(p)),
    "tras_B11": lambda p: p.mundo.cadena == "ayudo" and p.mundo.ronda_B11 == p.mundo.ronda - 1,
}


def cumple(p, carta):
    return all(REGISTRO[c](p) for c in carta.get("condiciones", []))
