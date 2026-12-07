# Sistema de aforo vehicular manual

Aplicacion de escritorio en Python para reproducir videos y registrar manualmente
el conteo de motos, carros, camionetas, autobuses y trailers. El video se decodifica
en un hilo de trabajo para mantener disponible la interfaz.

## Estructura

```text
Analisis de Videos/
|-- main.py
|-- requirements.txt
|-- README.md
|-- aforo/
|   |-- __init__.py
|   |-- counter.py
|   |-- gui.py
|   |-- persistence.py
|   `-- video_stream.py
|-- tests/
|   |-- test_counter.py
|   |-- test_gui_actions.py
|   |-- test_persistence.py
|   `-- test_video_stream.py
|-- video_*.mp4
`-- aforo_<nombre_del_video>.txt  (se crea al terminar cada reproduccion)
```

## Requisitos

- Python 3.10 o posterior.
- Tkinter (incluido en la distribucion oficial de Python para Windows).
- OpenCV y Pillow, declarados en `requirements.txt`.

## Instalacion y ejecucion

Abre PowerShell en la carpeta del proyecto y ejecuta:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

La aplicacion busca videos con extensiones MP4, AVI, MOV, MKV, WMV y M4V en la
misma carpeta que `main.py`. Selecciona un video de la lista para iniciar su
reproduccion.

## Uso

- `Q`: suma una moto.
- `W`: suma un carro.
- `E`: suma una camioneta.
- `R`: suma un autobus.
- `F`: suma un trailer.
- `Barra espaciadora`: pausa o reanuda el video.
- **Velocidad del video**: selecciona 1x, 1.5x, 2x o 3x con los botones
  situados encima de los controles de reproduccion.
- **Guardar aforo actual**: guarda inmediatamente los conteos del video
  seleccionado, aunque la reproduccion no haya terminado.
- **Reiniciar video y conteos**: vuelve al primer frame y pone en cero los
  contadores del video seleccionado; los contadores de otros videos no cambian.
- **Dibujar linea de referencia**: activa el modo de dibujo. Arrastra el mouse
  sobre el video; la linea se conserva durante el resto de esa reproduccion y
  al volver a seleccionar el mismo video en esta sesion. No altera el archivo
  original.

Cada video tiene contadores separados. Al llegar al final, se guarda
automaticamente `aforo_<nombre_del_video>.txt` junto al video, con el conteo
por categoria y el aforo total. El boton de guardado escribe el mismo archivo
con el conteo parcial actual; al finalizar se actualiza con el resultado final.
Reiniciar los contadores no borra un archivo guardado anteriormente, que se
actualiza al volver a guardar o finalizar la reproduccion. Si ocurre un error
de lectura o escritura, la aplicacion muestra un mensaje en pantalla.

## Pruebas

```powershell
python -m unittest discover -s tests -v
```

## Landing page SiT-LOG

La carpeta `landing-page/` contiene una landing page estatica e independiente
para presentar el Laboratorio Nacional en Sistemas de Transporte y Logistica.
No requiere instalar paquetes: abre `landing-page/index.html` en un navegador
o publica la carpeta en un servidor de sitios estaticos.
