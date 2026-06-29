"""
Genera texturas de EJEMPLO (tema neon / geometria 4D) para cada cara.
Crea, dentro de ./texturas/<cara>/:
  Imagenes estaticas:  grid.png, rings.png
  GIFs animados:       plasma.gif, pulse.gif

Crea, dentro de ./texturas/<cara>/:
  imagenes/  -> grid.png, rings.png   (imagenes estaticas)
  gifs/      -> plasma.gif, pulse.gif (animaciones)

En el programa: con el mouse sobre una cara,
  I -> cicla SOLO las imagenes      G -> cicla SOLO los gifs
Puedes agregar tus propios .png/.jpg a imagenes/ y .gif a gifs/.
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw

BASE = "texturas"

# Color de acento (neon) por cara
CARAS = {
    "techo": (0, 240, 255),       # cyan
    "izquierda": (255, 0, 200),   # magenta
    "derecha": (90, 255, 130),    # verde
}


def rejilla(color, s=256):
    img = Image.new("RGBA", (s, s), (8, 8, 16, 255))
    d = ImageDraw.Draw(img)
    for i in range(0, s + 1, 32):
        d.line([(i, 0), (i, s)], fill=color + (255,), width=2)
        d.line([(0, i), (s, i)], fill=color + (255,), width=2)
    d.rectangle([2, 2, s - 3, s - 3], outline=(255, 255, 255, 255), width=3)
    return img


def anillos(color, s=256):
    img = Image.new("RGBA", (s, s), (8, 8, 16, 255))
    d = ImageDraw.Draw(img)
    c = s / 2
    for r in range(16, int(s / 1.1), 22):
        d.ellipse([c - r, c - r, c + r, c + r],
                  outline=color + (255,), width=3)
    d.ellipse([c - 7, c - 7, c + 7, c + 7], fill=(255, 255, 255, 255))
    return img


def plasma_gif(color, ruta, s=128, n=24):
    yy, xx = np.mgrid[0:s, 0:s]
    frames = []
    for k in range(n):
        t = 2 * math.pi * k / n
        v = (np.sin(xx / 16 + t) + np.sin(yy / 16 - t) +
             np.sin((xx + yy) / 24 + t) +
             np.sin(np.hypot(xx - s / 2, yy - s / 2) / 16 - t))
        v = (v + 4) / 8.0
        r = (v * color[0]).astype(np.uint8)
        g = (v * color[1]).astype(np.uint8)
        b = (v * color[2]).astype(np.uint8)
        frames.append(Image.fromarray(np.dstack([r, g, b]), "RGB"))
    frames[0].save(ruta, save_all=True, append_images=frames[1:],
                   duration=60, loop=0, disposal=2)


def pulse_gif(color, ruta, s=128, n=20):
    frames = []
    c = s / 2
    maxr = s * 0.72
    for k in range(n):
        img = Image.new("RGB", (s, s), (8, 8, 16))
        d = ImageDraw.Draw(img)
        fase = k / n
        for m in range(3):
            rr = ((fase + m / 3.0) % 1.0) * maxr
            atten = 1.0 - rr / maxr
            col = tuple(int(ch * atten) for ch in color)
            d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=col, width=4)
        frames.append(img)
    frames[0].save(ruta, save_all=True, append_images=frames[1:],
                   duration=70, loop=0, disposal=2)


def main():
    for nombre, color in CARAS.items():
        carpeta_img = os.path.join(BASE, nombre, "imagenes")
        carpeta_gif = os.path.join(BASE, nombre, "gifs")
        os.makedirs(carpeta_img, exist_ok=True)
        os.makedirs(carpeta_gif, exist_ok=True)
        rejilla(color).save(os.path.join(carpeta_img, "grid.png"))
        anillos(color).save(os.path.join(carpeta_img, "rings.png"))
        plasma_gif(color, os.path.join(carpeta_gif, "plasma.gif"))
        pulse_gif(color, os.path.join(carpeta_gif, "pulse.gif"))
        print(f"  {nombre}/imagenes: grid.png, rings.png  |  "
              f"{nombre}/gifs: plasma.gif, pulse.gif")
    print("Texturas de ejemplo generadas en ./texturas/")


if __name__ == "__main__":
    main()
