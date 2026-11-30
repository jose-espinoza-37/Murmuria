from engine.creencia import color, decaer, propagar
from engine.partida import Partida


def test_propaga_solo_si_la_fuente_llega_al_umbral(pueblo, cfg):
    pueblo.nodos["chismosa"].creencia["escasez"] = 29
    propagar(pueblo, cfg, set())
    assert pueblo.nodos["plaza"].valor("escasez") == 0
    pueblo.nodos["chismosa"].creencia["escasez"] = 40
    propagar(pueblo, cfg, set())
    esperado = cfg["propagacion"]["factor"] * 40 * 0.9
    assert abs(pueblo.nodos["plaza"].valor("escasez") - esperado) < 1e-9


def test_amarillo_y_naranja_decaen_sin_refuerzo(pueblo, cfg):
    pueblo.nodos["plaza"].creencia["escasez"] = 40
    pueblo.nodos["clientes"].creencia["escasez"] = 60
    decaer(pueblo, cfg, set())
    d = cfg["propagacion"]["decaimiento_semanal"]
    assert pueblo.nodos["plaza"].valor("escasez") == 40 - d
    assert pueblo.nodos["clientes"].valor("escasez") == 60 - d


def test_rojo_no_decae(pueblo, cfg):
    pueblo.nodos["plaza"].creencia["escasez"] = 85
    decaer(pueblo, cfg, set())
    assert pueblo.nodos["plaza"].valor("escasez") == 85


def test_con_refuerzo_no_decae(pueblo, cfg):
    pueblo.nodos["plaza"].creencia["escasez"] = 40
    decaer(pueblo, cfg, {("plaza", "escasez")})
    assert pueblo.nodos["plaza"].valor("escasez") == 40


def test_ritmo_una_siembra_en_semana_1_no_llega_a_rojo_pronto():
    """Una sola siembra a la chismosa: 🟡 en semana 1 y NINGÚN rojo en las 3 primeras semanas."""
    p = Partida(seed=5)
    from engine.cartas import CartaOfrecida
    carta = next(c for c in p.catalogo["A"] if c.id == "A_susurrar_chismosa")
    p.ofertas["A"][0] = CartaOfrecida(carta, "escasez")
    p.jugar_semana(0, 0)
    assert color(p.pueblo.nodos["chismosa"].valor("escasez"), p.cfg) == "amarillo"
    for _ in range(2):                                # semanas 2 y 3: A no siembra más (pasiva)
        p.jugar_semana(None, 0)
        rojos = [n.id for n in p.pueblo.nodos.values() if color(n.valor("escasez"), p.cfg) == "rojo"]
        assert rojos == []


def test_efectos_reales_llegan_con_una_semana_de_retardo():
    p = Partida(seed=2)
    from engine.cartas import CartaOfrecida
    for sem in range(1, 3):
        carta = next(c for c in p.catalogo["A"] if c.id == "A_carta_proveedor")
        p.ofertas["A"][0] = CartaOfrecida(carta, "escasez")
        res = p.jugar_semana(0, None)
        if sem == 1:
            assert res.dano_clientela == 0            # lo sembrado hoy no daña hoy
    assert res.dano_clientela > 0                      # la semana siguiente sí
