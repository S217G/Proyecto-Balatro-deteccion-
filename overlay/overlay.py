"""Overlay para Balatro: marca las cartas detectadas y sugiere la mejor mano.

    python overlay.py                    jugar con el overlay
    python overlay.py --imagen foto.png  analizar una captura, sin overlay
"""
import argparse
import json
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from PIL import Image, ImageGrab

import windows
from detector import Detector
from mano import MANOS, PALOS, carta_desde_clase, mejores_jugadas
from seguimiento import Seguidor

AJUSTES = Path(__file__).resolve().parent / "ajustes.json"
TRANSPARENTE = "#ff00fe"
VERDE, ORO, FONDO, BLANCO, GRIS = "#35e07a", "#ffc233", "#14181c", "#ffffff", "#a9b4bd"
F8 = 0x77


def cargar_ajustes():
    ajustes = {"conf": 0.35, "tamano_mano": 8, "palo_debilitado": "Ninguno",
               "cajas": True, "niveles": {nombre: 1 for nombre in MANOS}}
    try:
        guardado = json.loads(AJUSTES.read_text(encoding="utf-8"))
        ajustes["niveles"].update(guardado.pop("niveles", {}))
        ajustes.update(guardado)
    except (OSError, ValueError):
        pass
    return ajustes


def analizar(detecciones, ajustes):
    cartas = [carta_desde_clase(d.clase) for d in detecciones]
    debil = ajustes["palo_debilitado"] if ajustes["palo_debilitado"] in PALOS else None
    return cartas, mejores_jugadas(cartas, ajustes["niveles"], debil)


class Lector(threading.Thread):
    """Captura la ventana del juego y detecta en segundo plano."""

    def __init__(self, ajustes, titulo, siempre):
        super().__init__(daemon=True)
        self.ajustes, self.titulo, self.siempre = ajustes, titulo, siempre
        self.estado = "Cargando modelo..."
        self.cuadro = None  # (area, detecciones confirmadas)
        self.activo = True

    def run(self):
        try:
            detector = Detector()
        except Exception as error:
            self.estado = f"Error al cargar el modelo: {error}"
            return
        seguidor = Seguidor()
        while self.activo:
            try:
                self._paso(detector, seguidor)
            except Exception as error:
                self.cuadro = None
                self.estado = f"Error: {error}"
                time.sleep(1)

    def _paso(self, detector, seguidor):
        hwnd = windows.buscar_ventana(self.titulo)
        area = windows.area_cliente(hwnd)
        if area is None or not (self.siempre or windows.en_primer_plano(hwnd)):
            self.cuadro = None
            seguidor.reiniciar()
            self.estado = (f'Esperando la ventana "{self.titulo}"' if not hwnd
                           else "Pausado: Balatro no está en primer plano")
            time.sleep(0.3)
            return
        inicio = time.perf_counter()
        imagen = ImageGrab.grab(bbox=area, all_screens=True)
        detecciones = detector.detectar(imagen, self.ajustes["conf"])
        ancho = area[2] - area[0]
        self.cuadro = (area, seguidor.actualizar(detecciones, radio=0.018 * ancho))
        duracion = time.perf_counter() - inicio
        time.sleep(max(0.0, 0.1 - duracion))  # maximo 10 cuadros/s para no frenar el juego
        self.estado = (f"Detectando con {detector.nombre_dispositivo} "
                       f"({duracion * 1000:.0f} ms por cuadro)")


class App:
    def __init__(self, titulo, siempre, excluir):
        self.ajustes = cargar_ajustes()
        self.visible = True
        self.f8_antes = False

        self.raiz = tk.Tk()
        self.raiz.title("Balatro Ayuda")
        self.raiz.resizable(False, False)
        self._crear_controles()

        self.capa = tk.Toplevel(self.raiz)
        self.capa.title("Balatro Ayuda - capa")
        self.capa.overrideredirect(True)
        self.capa.attributes("-topmost", True)
        self.capa.attributes("-transparentcolor", TRANSPARENTE)
        self.lienzo = tk.Canvas(self.capa, bg=TRANSPARENTE, highlightthickness=0)
        self.lienzo.pack(fill="both", expand=True)
        hwnd = windows.hwnd_de(self.capa)
        windows.hacer_atravesable(hwnd)
        if excluir:
            if not windows.excluir_de_captura(hwnd):
                print("Aviso: Windows no permitió excluir el overlay de la captura.")
            windows.excluir_de_captura(windows.hwnd_de(self.raiz))
        self.capa.withdraw()

        self.lector = Lector(self.ajustes, titulo, siempre)
        self.lector.start()
        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.raiz.after(100, self.refrescar)

    # ---------- ventana de ajustes ----------
    def _crear_controles(self):
        marco = ttk.Frame(self.raiz, padding=10)
        marco.grid()
        self.estado = ttk.Label(marco, width=58)
        self.estado.grid(columnspan=4, sticky="w")
        self.resumen = ttk.Label(marco, width=58, justify="left", wraplength=400)
        self.resumen.grid(columnspan=4, sticky="w", pady=(4, 8))

        def variable(clave, tipo):
            var = tipo(value=self.ajustes[clave])

            def cambiar(*_):
                try:
                    self.ajustes[clave] = var.get()
                except tk.TclError:  # casilla a medio escribir
                    pass

            var.trace_add("write", cambiar)
            return var

        conf = variable("conf", tk.DoubleVar)
        ttk.Label(marco, text="Confianza mínima").grid(row=2, column=0, sticky="w")
        tk.Scale(marco, variable=conf, from_=0.2, to=0.8, resolution=0.05,
                 orient="horizontal", length=180).grid(row=2, column=1, columnspan=3, sticky="w")
        ttk.Label(marco, text="Cartas en la mano").grid(row=3, column=0, sticky="w")
        ttk.Spinbox(marco, from_=1, to=20, width=5, textvariable=variable(
            "tamano_mano", tk.IntVar)).grid(row=3, column=1, sticky="w")
        ttk.Label(marco, text="Palo debilitado").grid(row=4, column=0, sticky="w", pady=2)
        ttk.Combobox(marco, state="readonly", width=10, values=["Ninguno"] + PALOS,
                     textvariable=variable("palo_debilitado", tk.StringVar)
                     ).grid(row=4, column=1, sticky="w")
        ttk.Checkbutton(marco, text="Marcar todas las cartas detectadas",
                        variable=variable("cajas", tk.BooleanVar)
                        ).grid(row=5, column=0, columnspan=4, sticky="w")

        niveles = ttk.LabelFrame(marco, text="Nivel de cada mano", padding=6)
        niveles.grid(row=6, column=0, columnspan=4, sticky="we", pady=6)
        for i, nombre in enumerate(MANOS):
            var = tk.IntVar(value=self.ajustes["niveles"][nombre])

            def cambiar(*_, n=nombre, v=var):
                try:
                    self.ajustes["niveles"][n] = max(1, v.get())
                except tk.TclError:
                    pass

            var.trace_add("write", cambiar)
            ttk.Label(niveles, text=nombre).grid(row=i // 2, column=i % 2 * 2, sticky="w", padx=4)
            ttk.Spinbox(niveles, from_=1, to=99, width=4, textvariable=var
                        ).grid(row=i // 2, column=i % 2 * 2 + 1, padx=(0, 10))
        ttk.Label(marco, text="F8 muestra u oculta el overlay. No se consideran comodines."
                  ).grid(row=7, column=0, columnspan=4, sticky="w")

    # ---------- overlay ----------
    def refrescar(self):
        f8 = windows.tecla_pulsada(F8)
        if f8 and not self.f8_antes:
            self.visible = not self.visible
        self.f8_antes = f8
        self.estado.config(text=self.lector.estado)

        cuadro = self.lector.cuadro
        if cuadro is None:
            self.capa.withdraw()
            self.resumen.config(text="")
        else:
            area, detecciones = cuadro
            cartas, jugadas = analizar(detecciones, self.ajustes)
            lineas = self.texto(cartas, jugadas)
            self.resumen.config(text="\n".join(t for t, _, _ in lineas))
            if self.visible:
                self.dibujar(area, detecciones, cartas, jugadas, lineas)
                self.capa.deiconify()
            else:
                self.capa.withdraw()
        self.raiz.after(100, self.refrescar)

    def texto(self, cartas, jugadas):
        """Lineas del panel como (texto, color, tamano)."""
        total = self.ajustes["tamano_mano"]
        completo = len(cartas) == total
        lineas = [(f"Detectadas {len(cartas)}/{total}: " + " ".join(map(str, cartas)),
                   VERDE if completo else ORO, 11)]
        if not jugadas:
            return lineas + [("Sin cartas en la mano", GRIS, 11)]
        mejor = jugadas[0]
        lineas.append((f"{mejor.nombre}: " + " ".join(str(cartas[i]) for i in mejor.indices), BLANCO, 17))
        lineas.append((f"{mejor.fichas} fichas × {mejor.multi} = {mejor.puntos} (sin comodines)", ORO, 12))
        for j in jugadas[1:]:
            lineas.append((f"{j.nombre}: " + " ".join(str(cartas[i]) for i in j.indices)
                           + f"  ({j.puntos})", GRIS, 10))
        if len(cartas) < total:
            lineas.append(("Faltan cartas: la sugerencia puede no ser la mejor", ORO, 10))
        elif len(cartas) > total:
            lineas.append(("Hay más cartas que el tamaño de mano indicado", ORO, 10))
        return lineas

    def dibujar(self, area, detecciones, cartas, jugadas, lineas):
        x1, y1, x2, y2 = area
        ancho, alto = x2 - x1, y2 - y1
        self.capa.geometry(f"{ancho}x{alto}+{x1}+{y1}")
        c = self.lienzo
        c.delete("all")
        elegidas = set(jugadas[0].indices) if jugadas else set()
        for i, (d, carta) in enumerate(zip(detecciones, cartas)):
            elegida = i in elegidas
            if not (elegida or self.ajustes["cajas"]):
                continue
            a, b, e, f = d.caja
            color = ORO if elegida else VERDE
            c.create_rectangle(a - 3, b - 3, e + 3, f + 3, outline=color, width=4 if elegida else 2)
            cx = (a + e) / 2
            etiqueta = c.create_text(cx, b - 18, text=("▼ " if elegida else "") + str(carta),
                                     fill=color, font=("Segoe UI", 12 if elegida else 10, "bold"))
            c.tag_lower(c.create_rectangle(c.bbox(etiqueta), fill=FONDO, outline=""), etiqueta)

        cx, y = ancho * 0.63, alto * 0.27
        textos = []
        for t, color, tam in lineas:
            item = c.create_text(cx, y, text=t, fill=color, anchor="n", font=("Segoe UI", tam, "bold"))
            textos.append(item)
            y = c.bbox(item)[3] + 2
        bx1 = min(c.bbox(i)[0] for i in textos) - 12
        bx2 = max(c.bbox(i)[2] for i in textos) + 12
        panel = c.create_rectangle(bx1, alto * 0.27 - 8, bx2, y + 6, fill=FONDO, outline=ORO, width=2)
        c.tag_lower(panel, textos[0])

    def cerrar(self):
        self.lector.activo = False
        try:
            AJUSTES.write_text(json.dumps(self.ajustes, indent=2, ensure_ascii=False), encoding="utf-8")
        finally:
            self.raiz.destroy()


def analizar_imagen(ruta):
    ajustes = cargar_ajustes()
    imagen = Image.open(ruta).convert("RGB")
    detecciones = sorted(Detector().detectar(imagen, ajustes["conf"]), key=lambda d: d.centro[0])
    cartas, jugadas = analizar(detecciones, ajustes)
    print(f"Cartas detectadas ({len(cartas)}):", " ".join(map(str, cartas)))
    for j in jugadas:
        print(f"  {j.nombre}: {' '.join(str(cartas[i]) for i in j.indices)} "
              f"-> {j.fichas} x {j.multi} = {j.puntos}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--imagen", help="analizar una captura y salir")
    p.add_argument("--titulo", default="Balatro", help="título de la ventana del juego")
    p.add_argument("--siempre", action="store_true", help="detectar aunque el juego no tenga el foco")
    p.add_argument("--sin-excluir", action="store_true",
                   help="permitir que el overlay salga en capturas y grabaciones (solo para pruebas)")
    args = p.parse_args()
    if args.imagen:
        analizar_imagen(args.imagen)
        return
    windows.activar_dpi()
    App(args.titulo, args.siempre, not args.sin_excluir).raiz.mainloop()


if __name__ == "__main__":
    main()
