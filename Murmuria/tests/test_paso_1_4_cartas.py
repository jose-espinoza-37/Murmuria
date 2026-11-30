from engine.cartas import CartaOfrecida, cargar_cartas, validar_carta
from engine.creencia import color
from engine.resolucion import Cambios, acumular_efectos, resolver_objetivos


def test_todas_las_cartas_son_validas(pueblo):
    ids_n, ids_m = set(pueblo.nodos), set(pueblo.mentiras)
    for j in ("A", "B"):
        cartas, pasiva = cargar_cartas(j)
        assert len(cartas) >= 10
        for c in cartas + [pasiva]:
            assert validar_carta(c, ids_n, ids_m) == [], c.id


def test_validador_detecta_errores(pueblo):
    cartas, _ = cargar_cartas("A")
    c = cartas[0]
    c.efectos = [{"tipo": "volar"}, {"tipo": "cambiar_sospecha", "a": ["fantasma"], "delta": 1}]
    errores = validar_carta(c, set(pueblo.nodos), set(pueblo.mentiras))
    assert len(errores) == 2


def test_objetivos_con_tokens(pueblo):
    assert len(resolver_objetivos(pueblo, ["@comerciantes"])) == 4
    otros = resolver_objetivos(pueblo, ["@otros_comerciantes"])
    assert len(otros) == 3 and pueblo.id_B not in otros
    assert len(resolver_objetivos(pueblo, ["@todos"])) == 12
    assert resolver_objetivos(pueblo, ["plaza", "@masa"]) == ["plaza", "clientes"]


def test_carta_de_siembra_genera_siembras(pueblo):
    cartas, _ = cargar_cartas("A")
    carta = next(c for c in cartas if c.id == "A_susurrar_chismosa")
    cambios = Cambios()
    acumular_efectos(pueblo, CartaOfrecida(carta, "escasez"), "A", cambios)
    assert cambios.siembras == [("chismosa", "escasez", 50, "carta:A_susurrar_chismosa")]
    assert cambios.nodos[("chismosa", "sospecha_A")] == 4


def test_carta_de_ofertas_sube_clientela_y_confianza_B(pueblo):
    cartas, _ = cargar_cartas("B")
    carta = next(c for c in cartas if c.id == "B_ofertas")
    cambios = Cambios()
    acumular_efectos(pueblo, CartaOfrecida(carta), "B", cambios)
    assert cambios.estado["clientela_B"] == 0.05
    assert cambios.estado["dinero_B"] == -25
    assert cambios.nodos[("clientes", "confianza_B")] == 4


def test_b_puede_bajar_la_confianza_de_los_npc_hacia_A(pueblo):
    cartas, _ = cargar_cartas("B")
    carta = next(c for c in cartas if c.id == "B_desmentir")
    cambios = Cambios()
    acumular_efectos(pueblo, CartaOfrecida(carta), "B", cambios)
    assert cambios.nodos[("plaza", "confianza_A")] < 0
    assert len(cambios.reducciones) == 3


def test_texto_de_la_carta_incluye_la_mentira(pueblo):
    cartas, _ = cargar_cartas("A")
    carta = next(c for c in cartas if c.id == "A_susurrar_chismosa")
    assert "escasez" in CartaOfrecida(carta, "escasez").texto(pueblo.mentiras)
