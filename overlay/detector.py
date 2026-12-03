"""Deteccion de las cartas de la mano con el modelo YOLO."""
from pathlib import Path

import torch
from ultralytics import YOLO

from mano import carta_desde_clase
from seguimiento import Deteccion, quitar_duplicadas

MODELO = Path(__file__).resolve().parent.parent / "balatro" / "best.pt"

# Zona de la ventana del juego donde esta la mano (fracciones: x1, y1, x2, y2)
ZONA_MANO = (0.27, 0.48, 1.0, 0.85)


class Detector:
    def __init__(self, modelo=MODELO, imgsz=1280):
        if not Path(modelo).exists():
            raise FileNotFoundError(f"No se encontro el modelo: {modelo}")
        self.modelo = YOLO(str(modelo))
        self.imgsz = imgsz
        self.dispositivo = 0 if torch.cuda.is_available() else "cpu"

    @property
    def nombre_dispositivo(self):
        return "CPU" if self.dispositivo == "cpu" else torch.cuda.get_device_name(0)

    def detectar(self, imagen, conf):
        """imagen: PIL RGB de la ventana del juego. Devuelve las cartas de la mano."""
        resultado = self.modelo.predict(
            imagen, conf=conf, imgsz=self.imgsz, device=self.dispositivo, verbose=False)[0]
        ancho, alto = imagen.size
        zx1, zy1, zx2, zy2 = ZONA_MANO
        detecciones = []
        for caja, c, cls in zip(resultado.boxes.xyxy.tolist(),
                                resultado.boxes.conf.tolist(),
                                resultado.boxes.cls.int().tolist()):
            d = Deteccion(self.modelo.names[cls], c, tuple(caja))
            x, y = d.centro
            if carta_desde_clase(d.clase) and zx1 <= x / ancho <= zx2 and zy1 <= y / alto <= zy2:
                detecciones.append(d)
        return quitar_duplicadas(detecciones, radio=0.012 * ancho)
