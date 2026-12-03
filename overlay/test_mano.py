from mano import Carta, carta_desde_clase, clasificar, mejores_jugadas
from seguimiento import Deteccion, Seguidor, quitar_duplicadas


def mano(texto):
    palos = {"p": "Pica", "c": "Corazon", "t": "Trebol", "d": "Diamante"}
    return [Carta(x[:-1], palos[x[-1]]) for x in texto.split()]


def test_clases_del_modelo():
    assert carta_desde_clase("As_Pica") == Carta("As", "Pica")
    assert carta_desde_clase("10_Corazon").fichas == 10
    assert carta_desde_clase("Carta_Volteada") is None


def test_tipos_de_mano():
    casos = {
        "Carta alta": "2p 7c 9d",
        "Par": "2p 2c 9d",
        "Doble par": "2p 2c 9d 9t",
        "Trío": "2p 2c 2d",
        "Escalera": "Asp 2c 3d 4t 5p",
        "Color": "2p 4p 6p 8p Kp",
        "Full": "2p 2c 2d 9t 9p",
        "Póker": "2p 2c 2d 2t",
        "Escalera de color": "10p Jp Qp Kp Asp",
        "Quintilla": "2p 2c 2d 2t 2p",
        "Full de color": "2p 2p 2p 9p 9p",
        "Quintilla de color": "2p 2p 2p 2p 2p",
    }
    for esperado, cartas in casos.items():
        assert clasificar(mano(cartas))[0] == esperado, cartas


def test_la_escalera_no_da_la_vuelta():
    assert clasificar(mano("Qp Kc Asd 2t 3p"))[0] == "Carta alta"


def test_puntaje_color():
    mejor = mejores_jugadas(mano("Kd 10d 7d 6d 4d 4p 9c"))[0]
    assert (mejor.nombre, mejor.fichas, mejor.multi) == ("Color", 35 + 37, 4)
    assert sorted(mejor.indices) == [0, 1, 2, 3, 4]


def test_solo_puntuan_las_cartas_de_la_mano():
    mejor = mejores_jugadas(mano("Asp Asc 3d 7t"))[0]
    assert (mejor.nombre, mejor.puntos, mejor.indices) == ("Par", (10 + 22) * 2, (0, 1))


def test_niveles_y_palo_debilitado():
    cartas = mano("Asp Asc")
    assert mejores_jugadas(cartas, niveles={"Par": 3})[0].puntos == (40 + 22) * 4
    assert mejores_jugadas(cartas, palo_debilitado="Corazon")[0].puntos == (10 + 11) * 2


def test_sin_cartas():
    assert mejores_jugadas([]) == []


def det(clase, conf, x):
    return Deteccion(clase, conf, (x, 100, x + 20, 130))


def test_duplicadas():
    unicas = quitar_duplicadas([det("2_Pica", 0.4, 10), det("3_Pica", 0.8, 12)], radio=15)
    assert [d.clase for d in unicas] == ["3_Pica"]


def test_seguidor_confirma_vota_y_olvida():
    s = Seguidor()
    assert s.actualizar([det("8_Pica", 0.6, 10)], 15) == []
    s.actualizar([det("9_Pica", 0.4, 11)], 15)
    assert [d.clase for d in s.actualizar([det("8_Pica", 0.6, 10)], 15)] == ["8_Pica"]
    assert len(s.actualizar([], 15)) == 1  # un parpadeo no la borra
    s.actualizar([], 15)
    assert s.actualizar([], 15) == []


def test_seguidor_descarta_baja_confianza():
    s = Seguidor()
    for _ in range(5):
        salida = s.actualizar([det("8_Pica", 0.36, 10)], 15)
    assert salida == []
