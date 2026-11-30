import random

from engine.modelos import crear_pueblo


def test_pueblo_tiene_12_nodos_y_4_comerciantes(pueblo):
    assert len(pueblo.nodos) == 12
    assert len(pueblo.ids_grupo("comerciante")) == 4
    assert len(pueblo.ids_grupo("fijo")) == 6
    assert len(pueblo.ids_grupo("masa")) == 2


def test_b_es_uno_de_los_comerciantes_y_solo_uno(pueblo):
    bs = [n for n in pueblo.nodos.values() if n.es_B]
    assert len(bs) == 1
    assert bs[0].grupo == "comerciante"
    assert bs[0].id == pueblo.id_B


def test_comerciantes_cambian_con_la_semilla():
    nombres = {tuple(n.nombre for n in crear_pueblo(random.Random(s)).nodos.values() if n.grupo == "comerciante")
               for s in range(20)}
    assert len(nombres) > 5
    puestos_B = {crear_pueblo(random.Random(s)).id_B for s in range(40)}
    assert len(puestos_B) == 4          # B cae en cualquiera de los 4 puestos


def test_comerciantes_no_se_repiten(pueblo):
    nombres = [pueblo.nodos[i].nombre for i in pueblo.ids_grupo("comerciante")]
    assert len(set(nombres)) == 4


def test_conexiones_son_simetricas(pueblo):
    for n in pueblo.nodos.values():
        for otro, peso in n.conexiones:
            assert (n.id, peso) in pueblo.nodos[otro].conexiones
            assert 0 < peso <= 1


def test_los_nodos_tienen_confianza_A_y_B(pueblo):
    for n in pueblo.nodos.values():
        assert 0 <= n.confianza_A <= 100
        assert 0 <= n.confianza_B <= 100
