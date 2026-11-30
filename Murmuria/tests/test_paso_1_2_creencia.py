from engine.creencia import calcular_creencia, cantidad_siembra, color, multiplicador_fuentes


def test_colores_segun_umbrales(cfg):
    assert color(0, cfg) is None
    assert color(29.9, cfg) is None
    assert color(30, cfg) == "amarillo"
    assert color(54.9, cfg) == "amarillo"
    assert color(55, cfg) == "naranja"
    assert color(79.9, cfg) == "naranja"
    assert color(80, cfg) == "rojo"
    assert color(100, cfg) == "rojo"


def test_multiplicador_por_fuentes(cfg):
    assert multiplicador_fuentes(1, cfg) == 1.0
    assert multiplicador_fuentes(2, cfg) == 1.5
    assert multiplicador_fuentes(3, cfg) == 2.0
    assert multiplicador_fuentes(7, cfg) == 2.0     # 3 o más


def test_sembrar_en_la_chismosa_da_amarillo(pueblo, cfg):
    chis = pueblo.nodos["chismosa"]          # confianza_A = 75
    cant = cantidad_siembra(chis, 50)        # 50 × 0.75
    assert cant == 37.5
    calcular_creencia(chis, "escasez", [("carta:x", cant)], cfg)
    assert color(chis.valor("escasez"), cfg) == "amarillo"


def test_dos_fuentes_valen_mas_que_una(pueblo, cfg):
    a, b = pueblo.nodos["plaza"], pueblo.nodos["clientes"]
    calcular_creencia(a, "escasez", [("f1", 10)], cfg)
    calcular_creencia(b, "escasez", [("f1", 5), ("f2", 5)], cfg)
    assert a.valor("escasez") == 10
    assert b.valor("escasez") == 15          # 10 × 1.5


def test_tres_fuentes_duplican(pueblo, cfg):
    n = pueblo.nodos["plaza"]
    calcular_creencia(n, "robo", [("f1", 5), ("f2", 5), ("f3", 10)], cfg)
    assert n.valor("robo") == 40             # 20 × 2


def test_la_creencia_no_pasa_de_100(pueblo, cfg):
    n = pueblo.nodos["plaza"]
    calcular_creencia(n, "robo", [("f1", 90), ("f2", 90)], cfg)
    assert n.valor("robo") == 100


def test_la_misma_fuente_repetida_no_cuenta_como_otra(pueblo, cfg):
    n = pueblo.nodos["plaza"]
    calcular_creencia(n, "robo", [("f1", 10)], cfg)
    calcular_creencia(n, "robo", [("f1", 10)], cfg)
    assert n.valor("robo") == 20             # sin multiplicador
