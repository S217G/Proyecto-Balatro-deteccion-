"""Estabiliza las detecciones entre cuadros para que las cartas no parpadeen."""
from collections import deque
from typing import NamedTuple


class Deteccion(NamedTuple):
    clase: str
    conf: float
    caja: tuple  # (x1, y1, x2, y2) en pixeles

    @property
    def centro(self):
        return ((self.caja[0] + self.caja[2]) / 2, (self.caja[1] + self.caja[3]) / 2)


def _distancia(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def quitar_duplicadas(detecciones, radio):
    """Si el modelo marca dos veces el mismo sitio, se queda con la mas segura."""
    unicas = []
    for d in sorted(detecciones, key=lambda d: d.conf, reverse=True):
        if all(_distancia(d.centro, u.centro) > radio for u in unicas):
            unicas.append(d)
    return unicas


class _Pista:
    def __init__(self, deteccion, memoria):
        self.historia = deque(maxlen=memoria)
        self.agregar(deteccion)

    def agregar(self, deteccion):
        self.ultima = deteccion
        self.historia.append(deteccion)
        self.perdidas = 0

    def clase(self):
        votos = {}
        for d in self.historia:
            votos[d.clase] = votos.get(d.clase, 0) + d.conf
        return max(votos, key=votos.get)


class Seguidor:
    def __init__(self, memoria=7, minimo=3, tolerancia=3, conf_confirmar=0.45):
        self.memoria = memoria
        self.minimo = minimo                  # apariciones para confirmar una carta
        self.tolerancia = tolerancia          # cuadros sin verla antes de olvidarla
        self.conf_confirmar = conf_confirmar  # al menos una vez debe superar esto
        self.pistas = []

    def reiniciar(self):
        self.pistas = []

    def actualizar(self, detecciones, radio):
        """Recibe las detecciones de un cuadro y devuelve las cartas confirmadas, de izquierda a derecha."""
        pares = sorted(
            ((_distancia(p.ultima.centro, d.centro), i, j)
             for i, p in enumerate(self.pistas) for j, d in enumerate(detecciones)),
        )
        pistas_usadas, det_usadas = set(), set()
        for dist, i, j in pares:
            if dist <= radio and i not in pistas_usadas and j not in det_usadas:
                self.pistas[i].agregar(detecciones[j])
                pistas_usadas.add(i)
                det_usadas.add(j)
        for i, p in enumerate(self.pistas):
            if i not in pistas_usadas:
                p.perdidas += 1
        self.pistas = [p for p in self.pistas if p.perdidas < self.tolerancia]
        self.pistas += [_Pista(d, self.memoria)
                        for j, d in enumerate(detecciones) if j not in det_usadas]

        confirmadas = [
            Deteccion(p.clase(), max(d.conf for d in p.historia), p.ultima.caja)
            for p in self.pistas
            if len(p.historia) >= self.minimo
            and max(d.conf for d in p.historia) >= self.conf_confirmar
        ]
        return sorted(confirmadas, key=lambda d: d.centro[0])
