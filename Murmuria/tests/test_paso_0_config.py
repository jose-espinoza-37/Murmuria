from engine.config import cargar_config, cargar_datos


def test_config_tiene_lo_basico(cfg):
    assert cfg["semanas_total"] == 6
    assert cfg["tiempo_eleccion_seg"] == 12
    assert cfg["umbrales"] == {"amarillo": 30, "naranja": 55, "rojo": 80}
    assert cfg["multiplicador_fuentes"] == {"1": 1.0, "2": 1.5, "3": 2.0}


def test_todos_los_json_de_datos_cargan():
    for nombre in ("nodos.json", "mentiras.json", "cartas_A.json", "cartas_B.json",
                   "textos/apertura.json", "textos/finales.json", "textos/consejos.json"):
        assert cargar_datos(nombre)
