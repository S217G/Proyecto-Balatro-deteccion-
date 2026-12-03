# Overlay de ayuda para Balatro

Capa transparente sobre el juego que marca las cartas detectadas y sugiere la mejor mano.
Captura la pantalla directamente: no necesita OBS, Docker ni RTMP.

## Uso (Windows 10 2004 o posterior)

1. Instalar dependencias: `pip install -r requirements.txt`
2. Abrir Balatro en **ventana** o **ventana sin bordes**.
3. Desde esta carpeta: `python overlay.py`

Se abre una ventana de ajustes. El overlay aparece cuando Balatro está en primer plano.

| En pantalla | Significado |
|---|---|
| Cuadro verde | Carta detectada |
| Cuadro dorado con ▼ | Carta que conviene jugar |
| "Detectadas 8/8" en verde | Se detectaron todas las cartas de la mano |
| Contador en amarillo | Faltan o sobran cartas: revisa antes de hacer caso |

- **F8**: mostrar u ocultar el overlay.
- **Confianza mínima**: bájala si faltan cartas, súbela si aparecen cartas que no existen.
- **Cartas en la mano**, **nivel de cada mano** y **palo debilitado** (jefes) se indican a mano.
- Los ajustes se guardan en `ajustes.json` al cerrar.

Para analizar una captura sin abrir el juego: `python overlay.py --imagen captura.png`

## Limitaciones

- No considera comodines, mejoras, ediciones ni sellos.
- Supone las reglas normales: escaleras y colores de 5 cartas.
- No sugiere descartes.
- Las cartas boca abajo se ignoran.
- Solo busca cartas en la zona habitual de la mano (`ZONA_MANO` en `detector.py`), pensada para 16:9.

## Pruebas

`python -m pytest`
