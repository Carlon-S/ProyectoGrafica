"""
Proyecto Computacion Grafica - inf451
Projection Mapping sobre un cubo 3D.

Usando un unico proyector se "mapea" sobre las 3 caras visibles de un cubo
fisico. El usuario mueve los vertices de cada cara con el mouse para calzarlas
con el cubo real, les asigna colores y texturas (imagenes y GIFs animados),
y puede proyectar un teseracto (hipercubo 4D) repartido entre las 3 caras.

PUNTOS DE LA RUBRICA implementados:
  1. Dibujar caras (quads).                          [5 pts]
  2. Pantalla completa sin bordes (solo OpenGL).     [5 pts]
  3. Desplazar los vertices con el mouse (picking).  [30 pts]
  4. Tres caras que calzan con las del cubo.         [10 pts]
  5. Distintos colores por cara (paleta HSV + hex).  [10 pts]
  6. Texturas en las caras: imagenes y GIFs.         [10 pts]
  7. Interaccion por teclado/mouse (teseracto 4D,    [20 pts]
     texturas, zoom, paleta, mover caras, ...).
  8. Creatividad: teseracto 4D, brillo, inmersion.   [10 pts]

ARQUITECTURA (resumen):
  - Las caras son cuadrilateros 2D editables; el zoom/desplazamiento es una
    transformacion de vista y el picking convierte el mouse a coordenadas
    de mundo para mover vertices o caras enteras.
  - El relleno usa el teselador de GLU; las texturas se mapean con
    perspectiva correcta (coordenadas homogeneas q).
  - El teseracto se calcula en 4D, se proyecta a 3D, y luego una camara 3D
    ajustada (DLT) a las esquinas del cubo lo proyecta a 2D; cada cara
    muestra (recortada) la porcion que le corresponde.

Controles:
  F11          -> alternar pantalla completa sin bordes (borderless)
  Rueda mouse  -> zoom in / zoom out (hacia el cursor)
  Mouse izq    -> sobre una ESQUINA: arrastrarla
                  arrastrar el INTERIOR de una cara: mover la cara entera
                  clic (sin arrastrar) en el interior: abrir paleta de color
  En la paleta -> clic en la caja (saturacion/brillo) y barra (tono)
                  Enter o ESC para cerrar
  I            -> (mouse sobre una cara) ciclar sus IMAGENES
  G            -> (mouse sobre una cara) ciclar sus GIFS
  T            -> (mouse sobre una cara) rotar la textura 90 grados
  F            -> (mouse sobre una cara) reflejar la textura (espejo)
  1            -> aplicar el set de texturas preseteadas (con su giro)
  A            -> (mouse sobre una cara) auto-loop de imagenes (slideshow)
  X            -> (mouse sobre una cara) quitar textura (vuelve a color)
  O            -> (mouse sobre una cara) abrir su carpeta de texturas
  Z            -> reiniciar SOLO el zoom y desplazamiento
  R            -> resetear caras, zoom y posicion
  4            -> activar/desactivar el cubo 4D (teseracto) en las caras
  Flechas      -> rotar el teseracto (planos XW e YW)
  , .          -> rotar el teseracto (plano ZW)
  W S          -> inmersion 4D (acercar/alejar la perspectiva 4D)
  + -          -> aumentar/disminuir la velocidad del giro
  V            -> invertir la direccion del giro
  P            -> activar/desactivar el latido (pulso de escala)
  C            -> activar/desactivar el brillo/resplandor (glow)
  Espacio      -> pausar/reanudar el giro automatico del teseracto
  H            -> mostrar/ocultar el manual de controles
  ESC          -> cerrar paleta/manual, o salir

Texturas: cada cara lee de texturas/<cara>/imagenes/ (.png/.jpg) y de
texturas/<cara>/gifs/ (.gif). Con el mouse sobre la cara: I cicla imagenes,
G cicla gifs, A recorre las imagenes en bucle automatico.
"""

import os
import sys
import colorsys
from math import sin, cos, pi, hypot

import numpy as np
import pygame
from PIL import Image
from pygame.locals import DOUBLEBUF, OPENGL
from pygame._sdl2 import video as sdl2video
from OpenGL.GL import (
    glClear, glClearColor, glColor3f, glColor4f, glBegin, glEnd, glVertex2f,
    glVertex3dv, glViewport, glMatrixMode, glLoadIdentity, glOrtho,
    glLineWidth, glPushMatrix, glPopMatrix, glTranslatef, glScalef,
    glEnable, glDisable, glBlendFunc, glTexCoord2f, glTexCoord4f,
    glGenTextures, glDeleteTextures, glBindTexture, glTexImage2D,
    glTexParameteri,
    GL_COLOR_BUFFER_BIT, GL_QUADS, GL_LINES, GL_LINE_LOOP, GL_TRIANGLE_FAN,
    GL_PROJECTION, GL_MODELVIEW, GL_TEXTURE_2D, GL_BLEND,
    GL_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_LINEAR, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE, GL_REPEAT,
)
from OpenGL.GLU import (
    gluNewTess, gluTessCallback, gluTessProperty,
    gluTessBeginPolygon, gluTessEndPolygon,
    gluTessBeginContour, gluTessEndContour, gluTessVertex,
    GLU_TESS_BEGIN, GLU_TESS_VERTEX, GLU_TESS_END, GLU_TESS_COMBINE,
    GLU_TESS_WINDING_RULE, GLU_TESS_WINDING_NONZERO,
)

# Tamano de ventana inicial (en modo ventana)
ANCHO, ALTO = 1280, 720

RADIO_AGARRE = 25      # tolerancia (px de pantalla) para agarrar una esquina
RADIO_MARCADOR = 5     # radio del circulo que marca cada vertice
ZOOM_MIN, ZOOM_MAX = 0.2, 6.0
AUTO_INTERVALO_MS = 1500   # tiempo entre imagenes en el auto-loop (slideshow)
UMBRAL_CLIC = 4            # px: mas que esto al arrastrar = mover, no clic


# --------------------------------------------------------------------------
# Utilidades de ventana / proyeccion
# --------------------------------------------------------------------------
def activar_dpi_aware():
    """En Windows, evita que el escalado de pantalla (125%, 150%, etc.)
    reporte una resolucion mas chica que la real."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def configurar_proyeccion(ancho, alto):
    """Coordenadas 2D: (0,0) abajo-izquierda, (ancho,alto) arriba-derecha."""
    glViewport(0, 0, ancho, alto)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, ancho, 0, alto, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()


# --------------------------------------------------------------------------
# Geometria de las caras
# --------------------------------------------------------------------------
def caras_cubo(ancho, alto):
    """3 caras visibles de un cubo, generadas como una PROYECCION EN
    PERSPECTIVA real del cubo 3D (CARA_3D). Asi las esquinas son
    geometricamente consistentes y el teseracto calza perfectamente."""
    # Camara fija mirando el cubo desde (3,3,3)
    s = (0.7071, 0.0, -0.7071)
    u = (-0.4082, 0.8165, -0.4082)
    f = (-0.5774, -0.5774, -0.5774)
    eye = (3.0, 3.0, 3.0)
    focal = 4.0

    def proj(p):
        dx, dy, dz = p[0] - eye[0], p[1] - eye[1], p[2] - eye[2]
        depth = f[0] * dx + f[1] * dy + f[2] * dz
        if depth < 1e-6:
            depth = 1e-6
        return [(s[0] * dx + s[1] * dy + s[2] * dz) * focal / depth,
                (u[0] * dx + u[1] * dy + u[2] * dz) * focal / depth]

    crudo = {n: [proj(p) for p in pts] for n, pts in CARA_3D.items()}
    todos = [pt for pts in crudo.values() for pt in pts]
    xs = [p[0] for p in todos]
    ys = [p[1] for p in todos]
    escala = (min(ancho, alto) * 0.55 /
              max(max(xs) - min(xs), max(ys) - min(ys)))
    bx, by = (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
    cx, cy = ancho / 2.0, alto / 2.0

    def mapear(pts):
        return [[cx + (x - bx) * escala, cy + (y - by) * escala]
                for (x, y) in pts]

    base = {"tex": None, "img_idx": -1, "gif_idx": -1,
            "auto": False, "auto_acum": 0.0, "tex_rot": 0, "tex_flip": False}
    colores = {"techo": [0.35, 0.70, 1.00],
               "izquierda": [0.20, 0.50, 0.85],
               "derecha": [0.12, 0.35, 0.65]}
    return [{"nombre": n, "color": colores[n],
             "vertices": mapear(crudo[n]), **base}
            for n in ("techo", "izquierda", "derecha")]


def esquina_cercana(px, py, caras, radio):
    """Esquina mas cercana a (px,py) en cualquier cara: (cara, esquina)|None."""
    mejor = None
    mejor_dist2 = radio * radio
    for fi, cara in enumerate(caras):
        for ci, (vx, vy) in enumerate(cara["vertices"]):
            d2 = (vx - px) ** 2 + (vy - py) ** 2
            if d2 <= mejor_dist2:
                mejor_dist2 = d2
                mejor = (fi, ci)
    return mejor


def punto_en_poligono(px, py, vertices):
    """Test punto-en-poligono (ray casting)."""
    dentro = False
    n = len(vertices)
    j = n - 1
    for i in range(n):
        xi, yi = vertices[i]
        xj, yj = vertices[j]
        if ((yi > py) != (yj > py)) and \
           (px < (xj - xi) * (py - yi) / (yj - yi) + xi):
            dentro = not dentro
        j = i
    return dentro


# --------------------------------------------------------------------------
# Coordenadas: pantalla <-> mundo (con zoom y desplazamiento)
# --------------------------------------------------------------------------
def mouse_a_pantalla(mx, my, alto):
    """Mouse (y hacia abajo) -> coords de pantalla GL (y hacia arriba)."""
    return mx, alto - my


def pantalla_a_mundo(sx, sy, zoom, off):
    """Coords de pantalla -> coords de mundo (deshace zoom/desplazamiento)."""
    return (sx - off[0]) / zoom, (sy - off[1]) / zoom


# --------------------------------------------------------------------------
# Teselador (relleno robusto de poligonos)
# --------------------------------------------------------------------------
def crear_teselador():
    """Crea y configura el teselador de GLU. Sirve para rellenar poligonos
    de forma robusta (convexos, concavos o auto-intersectados), calculando
    automaticamente los triangulos y los puntos de cruce."""
    def _combinar(coords, datos_vert, pesos):
        # Callback que se ejecuta en los puntos de cruce: crea el vertice
        # nuevo necesario para rellenar correctamente.
        return (coords[0], coords[1], coords[2])

    tess = gluNewTess()
    gluTessProperty(tess, GLU_TESS_WINDING_RULE, GLU_TESS_WINDING_NONZERO)
    gluTessCallback(tess, GLU_TESS_BEGIN, glBegin)
    gluTessCallback(tess, GLU_TESS_VERTEX, glVertex3dv)
    gluTessCallback(tess, GLU_TESS_END, glEnd)
    gluTessCallback(tess, GLU_TESS_COMBINE, _combinar)
    return tess


def dibujar_cara(tess, vertices, color):
    """Rellena una cara (lista de 4 vertices 2D) con un color solido,
    usando el teselador para que se vea bien con cualquier forma."""
    glColor3f(*color)
    gluTessBeginPolygon(tess, None)
    gluTessBeginContour(tess)
    for (x, y) in vertices:
        coord = (float(x), float(y), 0.0)
        gluTessVertex(tess, coord, coord)
    gluTessEndContour(tess)
    gluTessEndPolygon(tess)


def dibujar_contorno(vertices, color):
    """Dibuja el borde (lineas) de una cara para ver bien su deformacion."""
    glColor3f(*color)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    for (x, y) in vertices:
        glVertex2f(x, y)
    glEnd()


# --------------------------------------------------------------------------
# Texto en OpenGL (via textura de fuente de pygame)
# --------------------------------------------------------------------------
def dibujar_texto(texto, x, y, font, cache):
    """Dibuja texto en OpenGL. Renderiza el texto con pygame a una textura
    (la guarda en 'cache' para no rehacerla cada frame) y la pinta en (x, y),
    que es la esquina inferior-izquierda del texto."""
    clave = (texto, font.get_height())
    if clave not in cache:
        surf = font.render(texto, True, (255, 255, 255))
        datos = pygame.image.tostring(surf, "RGBA", True)
        w, h = surf.get_size()
        texid = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texid)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0,
                     GL_RGBA, GL_UNSIGNED_BYTE, datos)
        glBindTexture(GL_TEXTURE_2D, 0)
        cache[clave] = (texid, w, h)

    texid, w, h = cache[clave]
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glBindTexture(GL_TEXTURE_2D, texid)
    glColor3f(1.0, 1.0, 1.0)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex2f(x, y)
    glTexCoord2f(1, 0); glVertex2f(x + w, y)
    glTexCoord2f(1, 1); glVertex2f(x + w, y + h)
    glTexCoord2f(0, 1); glVertex2f(x, y + h)
    glEnd()
    glBindTexture(GL_TEXTURE_2D, 0)
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_BLEND)


def dibujar_texto_centrado(texto, y, font, cache, ancho):
    """Dibuja texto centrado horizontalmente en la pantalla, a la altura y."""
    w, _ = font.size(texto)
    dibujar_texto(texto, (ancho - w) / 2, y, font, cache)


def limpiar_cache_texto(cache):
    """Libera de la GPU las texturas de texto guardadas en el cache."""
    for (texid, _, _) in cache.values():
        glDeleteTextures([texid])
    cache.clear()


# Lista de controles que se muestra en el manual (H). Texto breve para que
# el panel quepa en el lado izquierdo sin tapar el cubo.
CONTROLES = [
    ("F11", "Pantalla completa"),
    ("Rueda", "Zoom al cursor"),
    ("Z", "Reiniciar zoom"),
    ("R", "Reiniciar todo"),
    ("Clic esquina", "Mover vertice"),
    ("Arrastrar cara", "Mover la cara entera"),
    ("Clic interior", "Paleta de color"),
    ("I", "Ciclar imagenes"),
    ("G", "Ciclar gifs"),
    ("T", "Rotar textura 90"),
    ("F", "Reflejar textura (espejo)"),
    ("1", "Texturas preseteadas"),
    ("A", "Auto-loop imagenes"),
    ("X", "Quitar textura"),
    ("O", "Abrir carpeta"),
    ("4", "Cubo 4D (teseracto)"),
    ("Flechas", "Rotar el 4D"),
    (",  .", "Rotar plano ZW"),
    ("W  S", "Inmersion 4D (acercar/alejar)"),
    ("+  -", "Velocidad del giro"),
    ("V", "Invertir direccion"),
    ("P", "Latido (pulso)"),
    ("C", "Brillo (glow)"),
    ("Espacio", "Pausar giro 4D"),
    ("H", "Mostrar/ocultar manual"),
    ("ESC", "Cerrar / salir"),
]


def dibujar_manual(ancho, alto, font_g, font_p, cache):
    """Panel compacto anclado al lado izquierdo (no tapa el cubo central)."""
    lineas = [f"{t}   -   {d}" for t, d in CONTROLES]
    pad = 18
    lh = font_p.get_height() + 8
    th = font_g.get_height()
    titulo = "CONTROLES (H)"
    maxw = max([font_p.size(s)[0] for s in lineas] + [font_g.size(titulo)[0]])
    pw = maxw + 2 * pad
    ph = pad + th + 8 + len(lineas) * lh + pad

    m = 24
    x0 = m
    y1 = alto - m
    x1 = x0 + pw
    y0 = y1 - ph

    _rrect(x0, y0, x1, y1, 16, (0.10, 0.10, 0.13))
    _rrect(x0, y0, x1, y1, 16, (0.35, 0.35, 0.42), relleno=False)

    y = y1 - pad - th
    dibujar_texto(titulo, x0 + pad, y, font_g, cache)
    y -= 8
    for s in lineas:
        y -= lh
        dibujar_texto(s, x0 + pad, y, font_p, cache)


# --------------------------------------------------------------------------
# Texturas (imagenes estaticas, GIF animado y secuencias de frames)
# --------------------------------------------------------------------------
BASE_TEX = "texturas"
EXTS_IMAGEN = (".png", ".jpg", ".jpeg", ".bmp")  # imagenes estaticas
EXT_GIF = ".gif"                                  # animaciones
# Cache: ruta -> lista de (texid, duracion_ms). Evita recargar.
_cache_tex = {}

# Texturas preseteadas (tecla 1): (archivo, grados de giro ANTIHORARIO).
# El archivo se busca en imagenes/ o gifs/ segun su extension.
PRESET_TEXTURAS = {
    "izquierda": ("Aurora.jpg", 90),
    "techo": ("Nebula.gif", 180),
    "derecha": ("Volcán.jpg", 180),
}


def asegurar_carpetas(caras):
    for cara in caras:
        os.makedirs(os.path.join(BASE_TEX, cara["nombre"], "imagenes"),
                    exist_ok=True)
        os.makedirs(os.path.join(BASE_TEX, cara["nombre"], "gifs"),
                    exist_ok=True)


def _textura_desde_pil(img):
    """Sube una imagen PIL como textura OpenGL y devuelve su id."""
    img = img.convert("RGBA")
    datos = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes(
        "raw", "RGBA")
    w, h = img.size
    texid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texid)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, datos)
    glBindTexture(GL_TEXTURE_2D, 0)
    return texid


def _cargar_archivo(ruta):
    """Carga una imagen o GIF. Devuelve lista de (texid, duracion_ms)."""
    img = Image.open(ruta)
    frames = []
    try:
        while True:
            dur = img.info.get("duration", 100) or 100
            frames.append((_textura_desde_pil(img), max(int(dur), 20)))
            img.seek(img.tell() + 1)
    except EOFError:
        pass
    return frames


def _listar(carpeta, extensiones):
    if not os.path.isdir(carpeta):
        return []
    return [os.path.join(carpeta, f) for f in sorted(os.listdir(carpeta))
            if f.lower().endswith(extensiones)]


def listar_imagenes(nombre_cara):
    """Imagenes estaticas de texturas/<cara>/imagenes/."""
    return _listar(os.path.join(BASE_TEX, nombre_cara, "imagenes"),
                   EXTS_IMAGEN)


def listar_gifs(nombre_cara):
    """GIFs animados de texturas/<cara>/gifs/."""
    return _listar(os.path.join(BASE_TEX, nombre_cara, "gifs"), (EXT_GIF,))


def obtener_frames(ruta):
    """Devuelve (con cache) los frames de un archivo (imagen o gif)."""
    if ruta not in _cache_tex:
        _cache_tex[ruta] = _cargar_archivo(ruta)
    return _cache_tex[ruta]


def nuevo_estado_tex(frames):
    """Crea el estado de animacion de una textura: lista de frames, indice
    del frame actual y tiempo acumulado."""
    return {"frames": frames, "idx": 0, "acum": 0.0}


def avanzar_animacion(estado, dt_ms):
    """Avanza el frame actual segun el tiempo transcurrido."""
    frames = estado["frames"]
    if len(frames) <= 1:
        return
    estado["acum"] += dt_ms
    dur = frames[estado["idx"]][1]
    while estado["acum"] >= dur:
        estado["acum"] -= dur
        estado["idx"] = (estado["idx"] + 1) % len(frames)
        dur = frames[estado["idx"]][1]


def _coords_q(v):
    """Coordenadas homogeneas q para mapeo de textura con perspectiva
    correcta en un cuadrilatero (corrige la distorsion en caras
    inclinadas). Devuelve [qA, qB, qC, qD]."""
    x1, y1 = v[0]
    x2, y2 = v[2]
    x3, y3 = v[1]
    x4, y4 = v[3]
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) < 1e-6:
        return [1.0, 1.0, 1.0, 1.0]
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
    px, py = x1 + t * (x2 - x1), y1 + t * (y2 - y1)
    dA = hypot(v[0][0] - px, v[0][1] - py)
    dB = hypot(v[1][0] - px, v[1][1] - py)
    dC = hypot(v[2][0] - px, v[2][1] - py)
    dD = hypot(v[3][0] - px, v[3][1] - py)
    if min(dA, dB, dC, dD) < 1e-6:
        return [1.0, 1.0, 1.0, 1.0]
    return [(dA + dC) / dC, (dB + dD) / dD,
            (dA + dC) / dA, (dB + dD) / dB]


def dibujar_cara_texturada(vertices, texid, rot=0, flip=False):
    """Dibuja la textura en la cara. 'rot' (0..3) la gira en pasos de 90;
    'flip' la refleja en espejo (horizontal)."""
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, texid)
    glColor3f(1.0, 1.0, 1.0)
    uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if flip:
        uv = [(1.0 - s, t) for (s, t) in uv]   # espejo horizontal
    q = _coords_q(vertices)
    glBegin(GL_QUADS)
    for i, (x, y) in enumerate(vertices):
        s, t = uv[(i + rot) % 4]   # rota la textura girando sus UV
        glTexCoord4f(s * q[i], t * q[i], 0.0, q[i])
        glVertex2f(x, y)
    glEnd()
    glBindTexture(GL_TEXTURE_2D, 0)
    glDisable(GL_TEXTURE_2D)


# --------------------------------------------------------------------------
# Teseracto (hipercubo 4D) renderizado por codigo sobre las caras
# --------------------------------------------------------------------------
# 16 vertices: todas las combinaciones de (+-1, +-1, +-1, +-1)
VERTS_4D = [(x, y, z, w)
            for x in (-1, 1) for y in (-1, 1)
            for z in (-1, 1) for w in (-1, 1)]
# 32 aristas: pares que difieren en exactamente una coordenada
ARISTAS_4D = [(a, b) for a in range(16) for b in range(a + 1, 16)
              if sum(1 for k in range(4)
                     if VERTS_4D[a][k] != VERTS_4D[b][k]) == 1]
# Planos de rotacion en 4D (pares de ejes)
PLANOS_4D = {"xy": (0, 1), "xz": (0, 2), "xw": (0, 3),
             "yz": (1, 2), "yw": (1, 3), "zw": (2, 3)}
# Cuanto llena el teseracto el cubo (1.0 = sus vertices llegan a las
# esquinas del cubo, es decir, lo mas grande sin salirse de las caras).
TESS_LLENADO = 1.0

# Coordenadas 3D (esquinas de un cubo unitario) de cada cara, EN EL MISMO
# orden en que se guardan sus vertices 2D. Las 3 caras comparten esquinas:
#   techo = cara y=+1, izquierda = cara z=+1, derecha = cara x=+1.
# Asi las 3 caras describen UN solo cubo y el teseracto se ve como un todo.
CARA_3D = {
    "techo": [(-1, 1, 1), (-1, 1, -1), (1, 1, -1), (1, 1, 1)],
    "izquierda": [(-1, -1, 1), (-1, 1, 1), (1, 1, 1), (1, -1, 1)],
    "derecha": [(1, 1, 1), (1, 1, -1), (1, -1, -1), (1, -1, 1)],
}


def _rot4(p, i, j, ang):
    """Rota el punto 4D 'p' un angulo 'ang' en el plano de los ejes i, j."""
    c, s = cos(ang), sin(ang)
    q = list(p)
    q[i] = p[i] * c - p[j] * s
    q[j] = p[i] * s + p[j] * c
    return q


def proyectar_teseracto_3d(angulos, dist=2.6, escala=1.0):
    """Rota el teseracto en 4D y lo proyecta a 3D.
    'dist' = distancia de la perspectiva 4D (mas chica = inmersion, el cubo
    interior crece). 'escala' = factor extra (para el efecto de latido)."""
    pts = []
    for v in VERTS_4D:
        p = list(v)
        for nombre, (i, j) in PLANOS_4D.items():
            a = angulos[nombre]
            if a:
                p = _rot4(p, i, j, a)
        # 4D -> 3D (perspectiva desde la 4a dimension)
        k4 = 1.0 / (dist - p[3])
        pts.append((p[0] * k4, p[1] * k4, p[2] * k4))
    # Escala para llenar el cubo: el coord. mas grande llega a TESS_LLENADO
    mx = max(max(abs(x), abs(y), abs(z)) for (x, y, z) in pts) or 1.0
    f = TESS_LLENADO * escala / mx
    return [(x * f, y * f, z * f) for (x, y, z) in pts]


# --- Camara 3D ajustada al cubo del usuario (DLT). Sea cual sea el tamano o
# la forma de las caras (cuadradas o rectangulares), se resuelve la proyeccion
# que lleva las esquinas 3D del cubo a las esquinas que tu calibraste. Asi el
# teseracto se ve correcto y las piezas calzan al juntar las caras. ---
def ajustar_camara(caras):
    """Matriz de proyeccion 3x4 (por DLT) que lleva las esquinas 3D del cubo
    a la pantalla, usando las 12 esquinas calibradas (4 por cara)."""
    filas = []
    for cara in caras:
        for (X, Y, Z), (u, v) in zip(CARA_3D[cara["nombre"]],
                                     cara["vertices"]):
            filas.append([X, Y, Z, 1, 0, 0, 0, 0,
                          -u * X, -u * Y, -u * Z, -u])
            filas.append([0, 0, 0, 0, X, Y, Z, 1,
                          -v * X, -v * Y, -v * Z, -v])
    _, _, vt = np.linalg.svd(np.array(filas, dtype=float))
    return vt[-1].reshape(3, 4)   # vector singular menor = solucion


def _proj_cam(P, p):
    """Proyecta un punto 3D 'p' a 2D usando la matriz de camara 'P' (3x4)."""
    x, y, z = p
    w = P[2, 0] * x + P[2, 1] * y + P[2, 2] * z + P[2, 3]
    if abs(w) < 1e-9:
        w = 1e-9
    return ((P[0, 0] * x + P[0, 1] * y + P[0, 2] * z + P[0, 3]) / w,
            (P[1, 0] * x + P[1, 1] * y + P[1, 2] * z + P[1, 3]) / w)


def _clip_segmento(p0, p1, poly):
    """Recorta el segmento p0-p1 al poligono convexo poly (Cyrus-Beck).
    Devuelve (q0, q1) recortado, o None si queda fuera."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] -
               poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    orient = 1.0 if area > 0 else -1.0
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t0, t1 = 0.0, 1.0
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        c = orient * (ex * (p0[1] - ay) - ey * (p0[0] - ax))
        m = orient * (ex * dy - ey * dx)
        if abs(m) < 1e-12:
            if c < 0:
                return None
        else:
            t = -c / m
            if m > 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return None
    return ((p0[0] + t0 * dx, p0[1] + t0 * dy),
            (p0[0] + t1 * dx, p0[1] + t1 * dy))


def dibujar_teseracto(caras, pts3d, P, brillo=False):
    """Proyecta el teseracto con la camara del cubo (una sola proyeccion 3D
    coherente) y, por cada cara, recorta su porcion al cuadrilatero de la
    cara (asi no quedan lineas en el vacio). Si 'brillo' es True, dibuja las
    aristas con resplandor (glow) por mezcla aditiva."""
    p2 = [_proj_cam(P, p) for p in pts3d]
    for cara in caras:
        c = cara["color"]
        # Fondo oscuro (mantiene el color de identidad de la cara)
        glColor3f(c[0] * 0.12, c[1] * 0.12, c[2] * 0.12)
        glBegin(GL_QUADS)
        for (x, y) in cara["vertices"]:
            glVertex2f(x, y)
        glEnd()

        # Recorta cada arista al cuadrilatero de ESTA cara
        segs = []
        for (a, b) in ARISTAS_4D:
            s = _clip_segmento(p2[a], p2[b], cara["vertices"])
            if s is not None:
                segs.append(s)

        m = max(c) or 1.0
        base = (min(c[0] / m, 1.0), min(c[1] / m, 1.0), min(c[2] / m, 1.0))

        if brillo:
            # Resplandor: pasadas anchas y tenues + nucleo brillante (aditivo)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            for ancho, alfa in ((11, 0.10), (6, 0.22)):
                glLineWidth(ancho)
                glColor4f(base[0], base[1], base[2], alfa)
                glBegin(GL_LINES)
                for s in segs:
                    glVertex2f(*s[0])
                    glVertex2f(*s[1])
                glEnd()
            glLineWidth(2.0)
            glColor4f(min(base[0] + 0.5, 1.0), min(base[1] + 0.5, 1.0),
                      min(base[2] + 0.5, 1.0), 1.0)
            glBegin(GL_LINES)
            for s in segs:
                glVertex2f(*s[0])
                glVertex2f(*s[1])
            glEnd()
            glDisable(GL_BLEND)
        else:
            glLineWidth(2.0)
            glColor3f(*base)
            glBegin(GL_LINES)
            for s in segs:
                glVertex2f(*s[0])
                glVertex2f(*s[1])
            glEnd()


# --------------------------------------------------------------------------
# Paleta de color (caja Saturacion/Brillo + barra de Tono + hex)
# --------------------------------------------------------------------------
def _clamp(x, a, b):
    """Limita x al rango [a, b]."""
    return a if x < a else (b if x > b else x)


def _rect(x0, y0, x1, y1, color, relleno=True):
    """Dibuja un rectangulo (relleno o solo el borde) con un color."""
    glColor3f(*color)
    if not relleno:
        glLineWidth(2.0)
        glBegin(GL_LINE_LOOP)
    else:
        glBegin(GL_QUADS)
    glVertex2f(x0, y0)
    glVertex2f(x1, y0)
    glVertex2f(x1, y1)
    glVertex2f(x0, y1)
    glEnd()


def _puntos_rrect(x0, y0, x1, y1, r, seg=6):
    """Perimetro (antihorario) de un rectangulo de esquinas redondeadas."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    esquinas = [
        ((x1 - r, y0 + r), -pi / 2, 0.0),     # inferior-derecha
        ((x1 - r, y1 - r), 0.0, pi / 2),      # superior-derecha
        ((x0 + r, y1 - r), pi / 2, pi),       # superior-izquierda
        ((x0 + r, y0 + r), pi, 3 * pi / 2),   # inferior-izquierda
    ]
    pts = []
    for (c, a0, a1) in esquinas:
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * i / seg
            pts.append((c[0] + cos(a) * r, c[1] + sin(a) * r))
    return pts


def _rrect(x0, y0, x1, y1, r, color, relleno=True):
    """Dibuja un rectangulo de esquinas redondeadas (radio r)."""
    pts = _puntos_rrect(x0, y0, x1, y1, r)
    glColor3f(*color)
    if relleno:
        glBegin(GL_TRIANGLE_FAN)
        glVertex2f((x0 + x1) / 2, (y0 + y1) / 2)
        for (x, y) in pts:
            glVertex2f(x, y)
        glVertex2f(pts[0][0], pts[0][1])
        glEnd()
    else:
        glLineWidth(2.0)
        glBegin(GL_LINE_LOOP)
        for (x, y) in pts:
            glVertex2f(x, y)
        glEnd()


def _circulo(cx, cy, r, color, relleno=True, segs=28):
    """Dibuja un circulo (relleno o solo el borde) de centro (cx,cy)."""
    glColor3f(*color)
    if relleno:
        glBegin(GL_TRIANGLE_FAN)
        glVertex2f(cx, cy)
        for i in range(segs + 1):
            a = 2 * pi * i / segs
            glVertex2f(cx + cos(a) * r, cy + sin(a) * r)
        glEnd()
    else:
        glLineWidth(2.0)
        glBegin(GL_LINE_LOOP)
        for i in range(segs):
            a = 2 * pi * i / segs
            glVertex2f(cx + cos(a) * r, cy + sin(a) * r)
        glEnd()


def geometria_paleta(ancho, alto, esquina):
    """Calcula los rectangulos del panel ubicado en una de las 4 esquinas
    de la pantalla (0=sup-izq, 1=sup-der, 2=inf-izq, 3=inf-der)."""
    pw = _clamp(ancho * 0.28, 300, 440)
    p = 18
    box_w = pw - 2 * p
    box_h = box_w * 0.60
    hue_h = 18
    gap = 14
    row_h = 46
    ph = p + box_h + gap + hue_h + gap + row_h + p
    m = 24

    if esquina == 0:      # superior-izquierda
        x0, y1 = m, alto - m
    elif esquina == 1:    # superior-derecha
        x0, y1 = ancho - m - pw, alto - m
    elif esquina == 2:    # inferior-izquierda
        x0, y1 = m, m + ph
    else:                 # inferior-derecha
        x0, y1 = ancho - m - pw, m + ph
    x1, y0 = x0 + pw, y1 - ph

    box = (x0 + p, y1 - p - box_h, x1 - p, y1 - p)
    hue = (x0 + p, box[1] - gap - hue_h, x1 - p, box[1] - gap)
    row_cy = (hue[1] - gap + y0 + p) / 2
    swatch = (x0 + p + 16, row_cy, 16)
    return {
        "panel": (x0, y0, x1, y1),
        "box": box,
        "hue": hue,
        "swatch": swatch,
        "rad": 16,
    }


def elegir_esquina(ancho, alto, fcx, fcy, permitidas=(0, 1, 2, 3)):
    """Devuelve la esquina (de las permitidas) cuyo panel queda mas lejos
    del centro de la cara (fcx, fcy), para no taparla."""
    mejor, mejor_d = permitidas[0], -1.0
    for e in permitidas:
        g = geometria_paleta(ancho, alto, e)
        px = (g["panel"][0] + g["panel"][2]) / 2
        py = (g["panel"][1] + g["panel"][3]) / 2
        d = (px - fcx) ** 2 + (py - fcy) ** 2
        if d > mejor_d:
            mejor_d, mejor = d, e
    return mejor


def dibujar_paleta(geo, h, s, v, font_g, font_p, cache):
    x0, y0, x1, y1 = geo["panel"]
    bx0, by0, bx1, by1 = geo["box"]
    hx0, hy0, hx1, hy1 = geo["hue"]
    scx, scy, sr = geo["swatch"]
    box_w, box_h = bx1 - bx0, by1 - by0
    hue_w = hx1 - hx0

    # Panel con esquinas redondeadas + borde
    _rrect(x0, y0, x1, y1, geo["rad"], (0.16, 0.16, 0.19))
    _rrect(x0, y0, x1, y1, geo["rad"], (0.32, 0.32, 0.38), relleno=False)

    # Caja Saturacion (x) / Brillo (y) para el tono actual.
    # Bilineal: blanco arriba-izq, color puro arriba-der, negro abajo.
    rh, gh, bh = colorsys.hsv_to_rgb(h, 1.0, 1.0)
    glBegin(GL_QUADS)
    glColor3f(0.0, 0.0, 0.0); glVertex2f(bx0, by0)   # abajo-izq (negro)
    glColor3f(0.0, 0.0, 0.0); glVertex2f(bx1, by0)   # abajo-der (negro)
    glColor3f(rh, gh, bh);    glVertex2f(bx1, by1)   # arriba-der (color)
    glColor3f(1.0, 1.0, 1.0); glVertex2f(bx0, by1)   # arriba-izq (blanco)
    glEnd()
    _rect(bx0, by0, bx1, by1, (0.32, 0.32, 0.38), relleno=False)

    # Marcador en la caja SV
    msx = bx0 + s * box_w
    msy = by0 + v * box_h
    _circulo(msx, msy, 7, (0.0, 0.0, 0.0), relleno=False)
    _circulo(msx, msy, 5, (1.0, 1.0, 1.0), relleno=False)

    # Barra de Tono (horizontal, todo el arcoiris)
    segs = 48
    glBegin(GL_QUADS)
    for i in range(segs):
        xa = hx0 + hue_w * i / segs
        xb = hx0 + hue_w * (i + 1) / segs
        ca = colorsys.hsv_to_rgb(i / segs, 1.0, 1.0)
        cb = colorsys.hsv_to_rgb((i + 1) / segs, 1.0, 1.0)
        glColor3f(*ca); glVertex2f(xa, hy0)
        glColor3f(*cb); glVertex2f(xb, hy0)
        glColor3f(*cb); glVertex2f(xb, hy1)
        glColor3f(*ca); glVertex2f(xa, hy1)
    glEnd()
    _rect(hx0, hy0, hx1, hy1, (0.32, 0.32, 0.38), relleno=False)

    # Marcador del tono
    hxm = hx0 + h * hue_w
    glColor3f(0.0, 0.0, 0.0); glLineWidth(5.0)
    glBegin(GL_LINES); glVertex2f(hxm, hy0 - 3); glVertex2f(hxm, hy1 + 3)
    glEnd()
    glColor3f(1.0, 1.0, 1.0); glLineWidth(2.0)
    glBegin(GL_LINES); glVertex2f(hxm, hy0 - 3); glVertex2f(hxm, hy1 + 3)
    glEnd()

    # Muestra (circulo) + codigo hex
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    _circulo(scx, scy, sr, (r, g, b))
    _circulo(scx, scy, sr, (0.5, 0.5, 0.5), relleno=False)
    hexs = "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))
    dibujar_texto(hexs, scx + sr + 14, scy - 13, font_g, cache)


def region_paleta(geo, sx, sy):
    """Devuelve 'sv', 'hue', 'panel' o 'fuera' segun donde caiga (sx, sy)."""
    bx0, by0, bx1, by1 = geo["box"]
    hx0, hy0, hx1, hy1 = geo["hue"]
    x0, y0, x1, y1 = geo["panel"]
    if bx0 <= sx <= bx1 and by0 <= sy <= by1:
        return "sv"
    if hx0 <= sx <= hx1 and hy0 <= sy <= hy1:
        return "hue"
    if x0 <= sx <= x1 and y0 <= sy <= y1:
        return "panel"
    return "fuera"


def valor_sv(geo, sx, sy):
    """Convierte la posicion (sx,sy) dentro de la caja en (saturacion, brillo)."""
    bx0, by0, bx1, by1 = geo["box"]
    s = _clamp((sx - bx0) / (bx1 - bx0), 0.0, 1.0)
    v = _clamp((sy - by0) / (by1 - by0), 0.0, 1.0)
    return s, v


def valor_hue(geo, sx):
    """Convierte la posicion sx dentro de la barra en el tono (hue) 0..1."""
    hx0, _, hx1, _ = geo["hue"]
    return _clamp((sx - hx0) / (hx1 - hx0), 0.0, 1.0)


# --------------------------------------------------------------------------
# Programa principal
# --------------------------------------------------------------------------
def main():
    activar_dpi_aware()
    pygame.init()
    pygame.font.init()

    desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]

    pantalla_completa = False
    ancho, alto = ANCHO, ALTO
    pygame.display.set_mode((ancho, alto), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("Projection Mapping - Paso 6")

    ventana = sdl2video.Window.from_display_module()
    ventana.position = (100, 100)

    configurar_proyeccion(ancho, alto)
    glClearColor(0.0, 0.0, 0.0, 1.0)

    font_g = pygame.font.SysFont("consolas", 26)
    font_p = pygame.font.SysFont("consolas", 18)
    cache_texto = {}

    tess = crear_teselador()
    caras = caras_cubo(ancho, alto)
    asegurar_carpetas(caras)

    zoom = 1.0
    off = [0.0, 0.0]

    arrastrando = None      # (cara, esquina) que se mueve, o None
    mov_cara = None         # indice de cara que se esta desplazando entera
    mov_ini = (0.0, 0.0)    # posicion (mundo) donde empezo el desplazamiento
    mov_last = (0.0, 0.0)   # ultima posicion (mundo) del mouse al desplazar
    mov_movido = False      # True si ya se arrastro (no fue un simple clic)
    paleta = None           # indice de cara con paleta abierta, o None
    pal_h = pal_s = pal_v = 0.0
    pal_esquina = 1         # esquina de pantalla donde se dibuja el panel
    arr_pal = None          # 'sv' | 'hue' | None
    manual = False          # mostrar la pantalla de controles
    teseracto = False       # proyectar el cubo 4D en las caras
    tess_pausa = False      # pausar el giro automatico del teseracto
    tess_ang = {k: 0.0 for k in PLANOS_4D}
    tess_dist = 2.6         # distancia de la perspectiva 4D (inmersion W/S)
    tess_vel = 1.0          # multiplicador de velocidad/direccion del giro
    tess_pulso = False      # efecto de latido (escala oscilante)
    tess_brillo = False     # aristas con resplandor (glow)
    tess_t = 0.0            # tiempo acumulado (para el latido)

    def aplicar_color():
        """Aplica el color HSV elegido en la paleta a la cara activa."""
        if paleta is not None:
            caras[paleta]["color"] = list(
                colorsys.hsv_to_rgb(pal_h, pal_s, pal_v))

    def cerrar_paleta():
        """Cierra la paleta de color."""
        nonlocal paleta, arr_pal
        paleta = None
        arr_pal = None

    def abrir_paleta(fi):
        """Abre la paleta para la cara fi, ubicandola en una esquina que no
        tape la cara (ni el manual, si esta abierto)."""
        nonlocal pal_h, pal_s, pal_v, paleta, pal_esquina
        r, g, b = caras[fi]["color"]
        pal_h, pal_s, pal_v = colorsys.rgb_to_hsv(r, g, b)
        paleta = fi
        vs = caras[fi]["vertices"]
        cwx = sum(p[0] for p in vs) / len(vs)
        cwy = sum(p[1] for p in vs) / len(vs)
        fcx = cwx * zoom + off[0]
        fcy = cwy * zoom + off[1]
        permitidas = (1, 3) if manual else (0, 1, 2, 3)
        pal_esquina = elegir_esquina(ancho, alto, fcx, fcy, permitidas)

    def reset_zoom():
        """Reinicia solo el zoom y el desplazamiento (no toca las caras)."""
        nonlocal zoom, off
        zoom = 1.0
        off = [0.0, 0.0]

    def reset_vista():
        """Reinicia todo: caras (posicion y color), zoom y desplazamiento."""
        nonlocal caras, zoom, off
        caras = caras_cubo(ancho, alto)
        zoom = 1.0
        off = [0.0, 0.0]

    def cara_bajo_mouse():
        """Indice de la cara que esta bajo el cursor del mouse, o None."""
        mp = pygame.mouse.get_pos()
        sx, sy = mouse_a_pantalla(mp[0], mp[1], alto)
        wx, wy = pantalla_a_mundo(sx, sy, zoom, off)
        for fi in range(len(caras) - 1, -1, -1):
            if punto_en_poligono(wx, wy, caras[fi]["vertices"]):
                return fi
        return None

    def avanzar_imagen(fi):
        """Pasa a la siguiente imagen de la cara fi (en bucle)."""
        imgs = listar_imagenes(caras[fi]["nombre"])  # rescanea carpeta
        if not imgs:
            return False
        caras[fi]["img_idx"] = (caras[fi]["img_idx"] + 1) % len(imgs)
        caras[fi]["tex"] = nuevo_estado_tex(
            obtener_frames(imgs[caras[fi]["img_idx"]]))
        return True

    def ciclar_imagenes():
        """Avanza a la siguiente imagen de la cara que esta bajo el mouse."""
        fi = cara_bajo_mouse()
        if fi is None:
            return
        if not avanzar_imagen(fi):
            print(f"[textura] No hay imagenes en texturas/"
                  f"{caras[fi]['nombre']}/imagenes/")

    def ciclar_gifs():
        """Avanza al siguiente GIF de la cara que esta bajo el mouse."""
        fi = cara_bajo_mouse()
        if fi is None:
            return
        caras[fi]["auto"] = False  # un gif manual detiene el auto-loop
        gifs = listar_gifs(caras[fi]["nombre"])  # rescanea carpeta
        if not gifs:
            print(f"[textura] No hay gifs en texturas/"
                  f"{caras[fi]['nombre']}/gifs/")
            return
        caras[fi]["gif_idx"] = (caras[fi]["gif_idx"] + 1) % len(gifs)
        caras[fi]["tex"] = nuevo_estado_tex(
            obtener_frames(gifs[caras[fi]["gif_idx"]]))

    def alternar_auto():
        """Activa/desactiva el recorrido automatico de imagenes (slideshow)
        de la cara bajo el mouse."""
        fi = cara_bajo_mouse()
        if fi is None:
            return
        caras[fi]["auto"] = not caras[fi]["auto"]
        if caras[fi]["auto"]:
            caras[fi]["auto_acum"] = 0.0
            avanzar_imagen(fi)  # muestra una imagen de inmediato

    def rotar_textura():
        """Rota 90 grados la textura de la cara bajo el mouse."""
        fi = cara_bajo_mouse()
        if fi is not None:
            caras[fi]["tex_rot"] = (caras[fi]["tex_rot"] + 1) % 4

    def reflejar_textura():
        """Refleja (espejo) la textura de la cara bajo el mouse."""
        fi = cara_bajo_mouse()
        if fi is not None:
            caras[fi]["tex_flip"] = not caras[fi]["tex_flip"]

    def aplicar_preset():
        """Carga el set de texturas preseteadas en sus caras, con su giro."""
        for cara in caras:
            datos = PRESET_TEXTURAS.get(cara["nombre"])
            if not datos:
                continue
            archivo, grados = datos
            sub = "gifs" if archivo.lower().endswith(EXT_GIF) else "imagenes"
            ruta = os.path.join(BASE_TEX, cara["nombre"], sub, archivo)
            if not os.path.isfile(ruta):
                print(f"[preset] Falta el archivo: {ruta}")
                continue
            cara["tex"] = nuevo_estado_tex(obtener_frames(ruta))
            # La rotacion interna ya es antihoraria: se aplica directo
            cara["tex_rot"] = (grados // 90) % 4
            cara["tex_flip"] = False
            cara["auto"] = False

    def quitar_textura():
        """Quita la textura de la cara bajo el mouse (vuelve a su color)."""
        fi = cara_bajo_mouse()
        if fi is not None:
            caras[fi]["tex"] = None
            caras[fi]["auto"] = False

    def abrir_carpeta():
        """Abre en el explorador la carpeta de texturas de la cara apuntada."""
        fi = cara_bajo_mouse()
        if fi is None:
            return
        carpeta = os.path.abspath(
            os.path.join(BASE_TEX, caras[fi]["nombre"]))
        os.makedirs(carpeta, exist_ok=True)
        try:
            os.startfile(carpeta)  # abre el explorador (Windows)
        except Exception:
            print(f"[carpeta] {carpeta}")

    reloj = pygame.time.Clock()
    corriendo = True
    while corriendo:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False

            elif evento.type == pygame.KEYDOWN:
                if evento.key == pygame.K_ESCAPE:
                    if paleta is not None:
                        cerrar_paleta()
                    elif manual:
                        manual = False
                    else:
                        corriendo = False
                elif evento.key == pygame.K_h:
                    manual = not manual
                elif evento.key == pygame.K_4:
                    teseracto = not teseracto
                elif evento.key == pygame.K_SPACE:
                    tess_pausa = not tess_pausa
                elif evento.key in (pygame.K_PLUS, pygame.K_EQUALS,
                                    pygame.K_KP_PLUS):
                    tess_vel = min(tess_vel + 0.25, 5.0)
                elif evento.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    tess_vel = max(tess_vel - 0.25, -5.0)
                elif evento.key == pygame.K_v:
                    tess_vel = -tess_vel        # invertir direccion
                elif evento.key == pygame.K_p:
                    tess_pulso = not tess_pulso
                elif evento.key == pygame.K_c:
                    tess_brillo = not tess_brillo
                elif evento.key == pygame.K_RETURN:
                    cerrar_paleta()
                elif evento.key == pygame.K_z:
                    reset_zoom()
                elif evento.key == pygame.K_i:
                    ciclar_imagenes()
                elif evento.key == pygame.K_g:
                    ciclar_gifs()
                elif evento.key == pygame.K_t:
                    rotar_textura()
                elif evento.key == pygame.K_f:
                    reflejar_textura()
                elif evento.key == pygame.K_1:
                    aplicar_preset()
                elif evento.key == pygame.K_a:
                    alternar_auto()
                elif evento.key == pygame.K_x:
                    quitar_textura()
                elif evento.key == pygame.K_o:
                    abrir_carpeta()
                elif evento.key == pygame.K_r:
                    cerrar_paleta()
                    reset_vista()
                elif evento.key == pygame.K_F11:
                    pantalla_completa = not pantalla_completa
                    old_w, old_h = ancho, alto
                    if pantalla_completa:
                        ancho, alto = desktop_w, desktop_h
                        ventana.borderless = True
                        ventana.size = (ancho, alto)
                        ventana.position = (0, 0)
                    else:
                        ancho, alto = ANCHO, ALTO
                        ventana.borderless = False
                        ventana.size = (ancho, alto)
                        ventana.position = (100, 100)
                    configurar_proyeccion(ancho, alto)
                    # Conserva colores y forma de las caras: escala los
                    # vertices al nuevo tamano (mantiene posicion relativa).
                    fx, fy = ancho / old_w, alto / old_h
                    for cara in caras:
                        for vert in cara["vertices"]:
                            vert[0] *= fx
                            vert[1] *= fy
                    cerrar_paleta()
                    reset_zoom()

            elif evento.type == pygame.MOUSEWHEEL:
                # Zoom hacia el cursor
                mp = pygame.mouse.get_pos()
                sx, sy = mouse_a_pantalla(mp[0], mp[1], alto)
                factor = 1.1 if evento.y > 0 else (1.0 / 1.1)
                z0 = zoom
                z1 = min(max(z0 * factor, ZOOM_MIN), ZOOM_MAX)
                off[0] = sx - z1 * (sx - off[0]) / z0
                off[1] = sy - z1 * (sy - off[1]) / z0
                zoom = z1

            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                sx, sy = mouse_a_pantalla(evento.pos[0], evento.pos[1], alto)
                if paleta is not None:
                    geo = geometria_paleta(ancho, alto, pal_esquina)
                    region = region_paleta(geo, sx, sy)
                    if region == "sv":
                        arr_pal = "sv"
                        pal_s, pal_v = valor_sv(geo, sx, sy)
                        aplicar_color()
                    elif region == "hue":
                        arr_pal = "hue"
                        pal_h = valor_hue(geo, sx)
                        aplicar_color()
                    elif region == "fuera":
                        cerrar_paleta()
                else:
                    wx, wy = pantalla_a_mundo(sx, sy, zoom, off)
                    esq = esquina_cercana(wx, wy, caras, RADIO_AGARRE / zoom)
                    if esq is not None:
                        arrastrando = esq
                    else:
                        # Clic en interior: candidato a mover la cara entera.
                        # Si se suelta sin arrastrar, abre la paleta.
                        for fi in range(len(caras) - 1, -1, -1):
                            if punto_en_poligono(wx, wy,
                                                 caras[fi]["vertices"]):
                                mov_cara = fi
                                mov_ini = (wx, wy)
                                mov_last = (wx, wy)
                                mov_movido = False
                                break

            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                if mov_cara is not None and not mov_movido:
                    abrir_paleta(mov_cara)   # fue un clic: abre la paleta
                arrastrando = None
                arr_pal = None
                mov_cara = None

            elif evento.type == pygame.MOUSEMOTION:
                sx, sy = mouse_a_pantalla(evento.pos[0], evento.pos[1], alto)
                if paleta is not None and arr_pal is not None:
                    geo = geometria_paleta(ancho, alto, pal_esquina)
                    if arr_pal == "sv":
                        pal_s, pal_v = valor_sv(geo, sx, sy)
                    else:  # 'hue'
                        pal_h = valor_hue(geo, sx)
                    aplicar_color()
                elif arrastrando is not None:
                    wx, wy = pantalla_a_mundo(sx, sy, zoom, off)
                    fi, ci = arrastrando
                    caras[fi]["vertices"][ci] = [wx, wy]
                elif mov_cara is not None:
                    wx, wy = pantalla_a_mundo(sx, sy, zoom, off)
                    dx, dy = wx - mov_last[0], wy - mov_last[1]
                    for vert in caras[mov_cara]["vertices"]:
                        vert[0] += dx
                        vert[1] += dy
                    mov_last = (wx, wy)
                    # Marca como "arrastre" si se alejo del punto inicial
                    if (hypot(wx - mov_ini[0], wy - mov_ini[1]) * zoom
                            > UMBRAL_CLIC):
                        mov_movido = True

        # ---- Animacion de texturas + auto-loop (slideshow) ----
        dt = reloj.get_time()  # ms del frame anterior
        for fi, cara in enumerate(caras):
            if cara["auto"]:
                cara["auto_acum"] += dt
                if cara["auto_acum"] >= AUTO_INTERVALO_MS:
                    cara["auto_acum"] = 0.0
                    avanzar_imagen(fi)
            if cara["tex"] is not None:
                avanzar_animacion(cara["tex"], dt)

        # ---- Rotacion del teseracto (giro automatico + teclado) ----
        tess_pts3d = None
        tess_P = None
        if teseracto:
            keys = pygame.key.get_pressed()
            paso = 0.0025 * dt   # velocidad de control manual
            if keys[pygame.K_LEFT]:
                tess_ang["xw"] -= paso
            if keys[pygame.K_RIGHT]:
                tess_ang["xw"] += paso
            if keys[pygame.K_UP]:
                tess_ang["yw"] += paso
            if keys[pygame.K_DOWN]:
                tess_ang["yw"] -= paso
            if keys[pygame.K_COMMA]:
                tess_ang["zw"] -= paso
            if keys[pygame.K_PERIOD]:
                tess_ang["zw"] += paso
            # Inmersion 4D: acercar (W) / alejar (S) la perspectiva 4D
            if keys[pygame.K_w]:
                tess_dist = max(tess_dist - 0.002 * dt, 1.7)
            if keys[pygame.K_s]:
                tess_dist = min(tess_dist + 0.002 * dt, 4.5)
            # Giro automatico con velocidad/direccion ajustable
            if not tess_pausa:
                tess_ang["xw"] += 0.0006 * dt * tess_vel
                tess_ang["yz"] += 0.0009 * dt * tess_vel
            tess_t += dt / 1000.0
            escala = 1.0 + 0.18 * sin(tess_t * 3.0) if tess_pulso else 1.0
            tess_pts3d = proyectar_teseracto_3d(tess_ang, tess_dist, escala)
            tess_P = ajustar_camara(caras)

        # ---- Dibujo ----
        glClear(GL_COLOR_BUFFER_BIT)

        glPushMatrix()
        glTranslatef(off[0], off[1], 0.0)
        glScalef(zoom, zoom, 1.0)
        if teseracto:
            # Una sola proyeccion 3D, recortada por cara; al unirlas se forma
            # el hipercubo (calza con caras de cualquier tamano/forma).
            dibujar_teseracto(caras, tess_pts3d, tess_P, tess_brillo)
        else:
            for cara in caras:
                if cara["tex"] is not None:
                    est = cara["tex"]
                    texid = est["frames"][est["idx"]][0]
                    dibujar_cara_texturada(cara["vertices"], texid,
                                           cara["tex_rot"], cara["tex_flip"])
                else:
                    dibujar_cara(tess, cara["vertices"], cara["color"])
        for fi, cara in enumerate(caras):
            dibujar_contorno(cara["vertices"], (1.0, 1.0, 1.0))
            # Circulos pequenos en cada vertice; el arrastrado se resalta
            act = arrastrando[1] if (arrastrando and
                                     arrastrando[0] == fi) else None
            for ci, (mx, my) in enumerate(cara["vertices"]):
                if ci == act:
                    _circulo(mx, my, RADIO_MARCADOR + 2, (1.0, 1.0, 0.0))
                else:
                    _circulo(mx, my, RADIO_MARCADOR, (1.0, 1.0, 1.0))
        glPopMatrix()

        if paleta is not None:
            geo = geometria_paleta(ancho, alto, pal_esquina)
            dibujar_paleta(geo, pal_h, pal_s, pal_v,
                           font_g, font_p, cache_texto)

        if manual:
            dibujar_manual(ancho, alto, font_g, font_p, cache_texto)
        else:
            dibujar_texto_centrado("Pulsa  H  para ver los controles",
                                   18, font_p, cache_texto, ancho)

        pygame.display.flip()
        reloj.tick(60)

    limpiar_cache_texto(cache_texto)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
