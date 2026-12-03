"""Funciones de la API de Windows: ubicar el juego y preparar la capa transparente."""
import ctypes
import os
from ctypes import wintypes

user32 = ctypes.windll.user32

user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x20
WS_EX_TOOLWINDOW = 0x80
WS_EX_LAYERED = 0x80000
WS_EX_NOACTIVATE = 0x08000000
WDA_EXCLUDEFROMCAPTURE = 0x11


def activar_dpi():
    """Sin esto, con la escala de Windows al 125/150 % las coordenadas salen corridas."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        user32.SetProcessDPIAware()


def buscar_ventana(titulo):
    return user32.FindWindowW(None, titulo)


def area_cliente(hwnd):
    """(x1, y1, x2, y2) en pantalla del interior de la ventana, o None si no es visible."""
    if not hwnd or user32.IsIconic(hwnd):
        return None
    rect, origen = wintypes.RECT(), wintypes.POINT(0, 0)
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        return None
    user32.ClientToScreen(hwnd, ctypes.byref(origen))
    if rect.right < 200 or rect.bottom < 200:
        return None
    return (origen.x, origen.y, origen.x + rect.right, origen.y + rect.bottom)


def en_primer_plano(hwnd):
    """True si el juego (o una ventana de este programa) tiene el foco."""
    actual = user32.GetForegroundWindow()
    if actual == hwnd:
        return True
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(actual, ctypes.byref(pid))
    return pid.value == os.getpid()


def hwnd_de(widget):
    widget.update_idletasks()
    return user32.GetAncestor(widget.winfo_id(), 2)  # GA_ROOT


def hacer_atravesable(hwnd):
    """Los clics pasan a traves de la capa y esta nunca roba el foco al juego."""
    estilo = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, estilo | WS_EX_LAYERED | WS_EX_TRANSPARENT
                          | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)


def excluir_de_captura(hwnd):
    """Evita que el modelo vea sus propios dibujos (Windows 10 2004 o posterior)."""
    return bool(user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE))


def tecla_pulsada(codigo):
    return bool(user32.GetAsyncKeyState(codigo) & 0x8000)
