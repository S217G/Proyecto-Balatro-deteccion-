"""Calculo de la mejor mano de Balatro (sin comodines ni mejoras de cartas)."""
from itertools import combinations
from typing import NamedTuple

RANGOS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "As"]
PALOS = ["Pica", "Corazon", "Trebol", "Diamante"]
SIMBOLOS = {"Pica": "♠", "Corazon": "♥", "Trebol": "♣", "Diamante": "♦"}

# nombre: (fichas, multi, fichas por nivel, multi por nivel)
MANOS = {
    "Carta alta": (5, 1, 10, 1),
    "Par": (10, 2, 15, 1),
    "Doble par": (20, 2, 20, 1),
    "Trío": (30, 3, 20, 2),
    "Escalera": (30, 4, 30, 3),
    "Color": (35, 4, 15, 2),
    "Full": (40, 4, 25, 2),
    "Póker": (60, 7, 30, 3),
    "Escalera de color": (100, 8, 40, 4),
    "Quintilla": (120, 12, 35, 3),
    "Full de color": (140, 14, 40, 4),
    "Quintilla de color": (160, 16, 50, 3),
}


class Carta(NamedTuple):
    rango: str
    palo: str

    @property
    def orden(self):
        return RANGOS.index(self.rango) + 2

    @property
    def fichas(self):
        if self.rango == "As":
            return 11
        return min(self.orden, 10)

    def __str__(self):
        rango = "A" if self.rango == "As" else self.rango
        return rango + SIMBOLOS[self.palo]


class Jugada(NamedTuple):
    nombre: str
    indices: tuple  # posiciones (en la lista recibida) de las cartas a jugar
    fichas: int
    multi: int

    @property
    def puntos(self):
        return self.fichas * self.multi


def carta_desde_clase(nombre):
    """'As_Pica' -> Carta('As', 'Pica'). Devuelve None si no es una carta jugable."""
    rango, _, palo = nombre.partition("_")
    if rango in RANGOS and palo in PALOS:
        return Carta(rango, palo)
    return None


def clasificar(cartas):
    """Devuelve (nombre de la mano, posiciones de las cartas que puntuan)."""
    n = len(cartas)
    todas = tuple(range(n))
    grupos = {}
    for i, c in enumerate(cartas):
        grupos.setdefault(c.rango, []).append(i)
    grupos = sorted(grupos.values(), key=lambda g: (len(g), cartas[g[0]].orden), reverse=True)
    tam = [len(g) for g in grupos]

    color = n == 5 and len({c.palo for c in cartas}) == 1
    ordenes = sorted({c.orden for c in cartas})
    escalera = len(ordenes) == 5 and (ordenes[4] - ordenes[0] == 4 or ordenes == [2, 3, 4, 5, 14])
    full = tam == [3, 2]

    if tam[0] == 5:
        return ("Quintilla de color" if color else "Quintilla"), todas
    if full and color:
        return "Full de color", todas
    if escalera and color:
        return "Escalera de color", todas
    if tam[0] == 4:
        return "Póker", tuple(grupos[0])
    if full:
        return "Full", todas
    if color:
        return "Color", todas
    if escalera:
        return "Escalera", todas
    if tam[0] == 3:
        return "Trío", tuple(grupos[0])
    if tam[:2] == [2, 2]:
        return "Doble par", tuple(grupos[0] + grupos[1])
    if tam[0] == 2:
        return "Par", tuple(grupos[0])
    return "Carta alta", tuple(grupos[0])


def puntuar(cartas, niveles=None, palo_debilitado=None):
    nombre, puntuan = clasificar(cartas)
    fichas, multi, mas_fichas, mas_multi = MANOS[nombre]
    extra = (niveles or {}).get(nombre, 1) - 1
    fichas += mas_fichas * extra
    multi += mas_multi * extra
    fichas += sum(cartas[i].fichas for i in puntuan if cartas[i].palo != palo_debilitado)
    return nombre, puntuan, fichas, multi


def mejores_jugadas(cartas, niveles=None, palo_debilitado=None, cuantas=3):
    """Mejores jugadas posibles, como maximo una por tipo de mano, de mayor a menor puntaje."""
    por_tipo = {}
    for n in range(1, min(5, len(cartas)) + 1):
        for combo in combinations(range(len(cartas)), n):
            nombre, puntuan, fichas, multi = puntuar(
                [cartas[i] for i in combo], niveles, palo_debilitado)
            jugada = Jugada(nombre, tuple(combo[i] for i in puntuan), fichas, multi)
            previa = por_tipo.get(nombre)
            if previa is None or (jugada.puntos, -len(jugada.indices)) > (previa.puntos, -len(previa.indices)):
                por_tipo[nombre] = jugada
    return sorted(por_tipo.values(), key=lambda j: j.puntos, reverse=True)[:cuantas]
