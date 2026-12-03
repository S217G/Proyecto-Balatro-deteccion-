# Balatro Vision: detección de cartas en tiempo real

Proyecto de visión por computador para el juego Balatro. Un modelo YOLO entrenado con capturas del juego reconoce el valor y el palo de las cartas.

Dataset: https://drive.google.com/file/d/14eFPDZgUzgdku4ZVP6ejXH8sBzTO7G7S/view?usp=sharing

Video Prueba Deteccion: https://drive.google.com/file/d/1NcRkeghjWr6Yqgz2d6LNIQRsFGl01zJA/view?usp=sharing

## Formas de uso

El proyecto se puede ejecutar de dos maneras independientes. Ambas usan el mismo modelo, `balatro/best.pt`.

| | Overlay | Docker |
|---|---|---|
| Dónde se ve | Sobre la ventana del juego | En el navegador (`http://localhost:5000`) |
| Qué muestra | Cartas detectadas y mejor mano sugerida | Video con los cuadros de detección |
| Qué necesita | Python en Windows | Docker Desktop y OBS Studio |
| Procesamiento | GPU NVIDIA si está disponible; si no, CPU | CPU |
| Carpeta | `overlay/` | `balatro/` |

Para jugar con ayuda en pantalla se recomienda el overlay.

## Estructura

```
balatro/
  best.pt              Modelo entrenado
  detect.py            Detección sobre el flujo de video y servidor web
  Dockerfile
  docker-compose.yml
  mediamtx.yml         Configuración del servidor de video
overlay/
  overlay.py           Programa principal y ventana de ajustes
  detector.py          Detección de las cartas de la mano
  seguimiento.py       Estabilización entre cuadros
  mano.py              Cálculo de la mejor mano
  windows.py           Funciones de la API de Windows
  test_mano.py         Pruebas
Entrenamiento balatro.ipynb
```

## Modelo

`best.pt` es un modelo YOLO26n entrenado a una resolución de 1280. Reconoce las 52 cartas de la baraja.

Se necesita `ultralytics` 8.4.45 o posterior.

## Overlay

Capa transparente que se dibuja sobre el juego. Captura la pantalla directamente, sin OBS ni Docker.

### Requisitos

- Windows 10 versión 2004 o posterior.
- Python 3.10 o posterior.
- Opcional: GPU NVIDIA con PyTorch compilado con CUDA (https://pytorch.org).

### Instalación y ejecución

Desde la carpeta del proyecto:

```powershell
cd overlay
pip install -r requirements.txt
python overlay.py
```

Balatro debe estar en modo ventana o ventana sin bordes. El overlay aparece cuando el juego está en primer plano.

### Uso

| En pantalla | Significado |
|---|---|
| Cuadro verde | Carta detectada |
| Cuadro dorado | Carta que conviene jugar |
| Contador en verde | Se detectaron todas las cartas de la mano |
| Contador en amarillo | Faltan o sobran cartas; la sugerencia puede estar equivocada |

La tecla F8 muestra u oculta el overlay. En la ventana de ajustes se configuran la confianza mínima, la cantidad de cartas en la mano, el nivel de cada tipo de mano y el palo debilitado por un jefe.

Para analizar una captura sin abrir el juego:

```powershell
python overlay.py --imagen captura.png
```

El overlay se excluye de las capturas de pantalla para que el modelo no vea sus propios dibujos, por lo que tampoco aparece en grabaciones.

### Limitaciones

- No considera comodines, mejoras, ediciones ni sellos.
- Supone las reglas normales: escaleras y colores de 5 cartas.
- No sugiere descartes.
- Ignora las cartas boca abajo.
- La zona donde busca la mano está pensada para pantallas 16:9.

Más detalles en [overlay/README.md](overlay/README.md).

## Docker

El video del juego se envía desde OBS a contenedores Docker y el resultado se ve en el navegador.

### Funcionamiento

1. OBS Studio captura la ventana de Balatro.
2. OBS envía el video por RTMP al puerto 1935.
3. El contenedor `rtmp-server` (MediaMTX) recibe y distribuye la señal.
4. El contenedor `balatro-ai` procesa el video con el modelo y dibuja los cuadros.
5. El resultado se publica en el puerto 5000.

### Requisitos

- Docker Desktop (con WSL 2 en Windows).
- OBS Studio.

### Instalación y ejecución

Desde la carpeta del proyecto:

```powershell
cd balatro
docker compose up --build
```

El sistema está listo cuando aparecen los mensajes `Serving Flask app 'detect'` y `Running on http://0.0.0.0:5000`.

### Configuración de OBS Studio

| Sección | Opción | Valor |
|---|---|---|
| Emisión | Servidor | `rtmp://127.0.0.1:1935/live` |
| Emisión | Clave de retransmisión | `balatro` |
| Salida | Codificador | H.264 (no usar H.265/HEVC) |
| Salida | Tasa de bits | 1500 a 2500 Kbps |
| Salida | Sintonización | zerolatency |
| Video | Resolución de salida | 1280x720 |
| Video | FPS | 10 a 15 |

Con la transmisión iniciada, abrir http://localhost:5000.

### Detección en Docker

`detect.py` usa una confianza mínima de 0.7, un valor con el que se dejan de detectar muchas cartas. Se puede bajar a un valor entre 0.35 y 0.5 modificando el parámetro `conf`.

### Solución de problemas

| Problema | Solución |
|---|---|
| `Reader is too slow` o `Discarding frames` | La CPU no alcanza a procesar. Bajar los FPS en OBS a 10 y, si no basta, la resolución (reduce la calidad de la detección). |
| `Skipping track 1 (H265)` | Cambiar el codificador de OBS a H.264. |
| `ModuleNotFoundError: flask` | Verificar que el Dockerfile incluya `RUN pip install flask` y reconstruir la imagen. |
| No se reconoce el comando `docker` | Abrir Docker Desktop y verificar que esté en el PATH. |

## Entrenamiento

El notebook `Entrenamiento balatro.ipynb` se ejecuta en Google Colab. Corresponde a un entrenamiento anterior (YOLOv8n con la versión 4 del dataset), no al modelo actual.

Para volver a entrenar, exportar el dataset desde Roboflow en formato YOLO y usar conjuntos separados de entrenamiento y validación.

## Pruebas

Desde la carpeta del proyecto:

```powershell
python -m pytest overlay
```
