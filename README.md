# Projection Mapping sobre un cubo 3D — inf451

Proyecto de Computación Gráfica: usando un único proyector, se "mapea" sobre
las 3 caras visibles de un cubo físico. Permite mover los vértices de cada
cara con el mouse para calzarlas con el cubo real, asignarles colores,
cargar texturas (imágenes y GIFs animados) y proyectar un **teseracto
(hipercubo 4D)** repartido entre las 3 caras.

Desarrollado en **Python + PyOpenGL + pygame**.

Repositorio: https://github.com/Carlon-S/ProyectoGrafica

## Obtener el proyecto (clonar desde GitHub)

En la máquina donde quieras correrlo:

1. Instala **Git**: https://git-scm.com/download/win
2. Clona el repositorio:

   ```bash
   git clone https://github.com/Carlon-S/ProyectoGrafica.git
   cd ProyectoGrafica
   ```

Luego sigue con **Requisitos** e **Instalación**.

> Alternativa sin Git: descarga el ZIP desde la página del repositorio
> (botón verde *Code → Download ZIP*) y descomprímelo.

## Requisitos

- **Python 3.10 o superior** (probado en 3.12).
- Las librerías de `requirements.txt`.

## Instalación (en una máquina nueva)

1. Instala Python desde https://www.python.org/downloads/
   - En Windows, marca **"Add python.exe to PATH"** durante la instalación.
2. Abre una terminal (PowerShell o CMD) en la carpeta del proyecto.
3. Instala las dependencias:

   ```bash
   python -m pip install -r requirements.txt
   ```

   > Si `PyOpenGL-accelerate` falla al compilar, no es obligatorio:
   > instala el resto con
   > `python -m pip install pygame PyOpenGL numpy Pillow`.

## Ejecutar

```bash
python main.py
```

(Opcional) Regenerar las texturas de ejemplo:

```bash
python gen_texturas.py
```

## Controles

| Tecla / acción | Función |
|----------------|---------|
| **F11** | Pantalla completa sin bordes |
| **Rueda del mouse** | Zoom hacia el cursor |
| **Z** | Reiniciar solo el zoom |
| **R** | Reiniciar todo (caras, colores, zoom) |
| **Clic en esquina** | Arrastrar ese vértice |
| **Arrastrar interior de la cara** | Mover la cara entera |
| **Clic (sin arrastrar) en el interior** | Abrir la paleta de color |
| **I** | (mouse sobre cara) ciclar imágenes |
| **G** | (mouse sobre cara) ciclar GIFs |
| **T** | (mouse sobre cara) rotar la textura 90° |
| **F** | (mouse sobre cara) reflejar la textura (espejo) |
| **1** | Aplicar el set de texturas preseteadas |
| **A** | (mouse sobre cara) auto-loop de imágenes |
| **X** | (mouse sobre cara) quitar textura |
| **O** | (mouse sobre cara) abrir su carpeta de texturas |
| **4** | Activar/desactivar el teseracto (cubo 4D) |
| **Flechas** | Rotar el teseracto (planos XW e YW) |
| **, .** | Rotar el teseracto (plano ZW) |
| **W / S** | Inmersión 4D (acercar/alejar la perspectiva 4D) |
| **+ / -** | Velocidad del giro del teseracto |
| **V** | Invertir la dirección del giro |
| **P** | Latido (pulso de escala) |
| **C** | Brillo / resplandor (glow) |
| **Espacio** | Pausar/reanudar el giro automático |
| **H** | Mostrar/ocultar el manual de controles |
| **ESC** | Cerrar paleta/manual, o salir |

## Texturas

Cada cara lee de su carpeta:

```
texturas/<cara>/imagenes/   -> .png / .jpg (imágenes estáticas)
texturas/<cara>/gifs/       -> .gif (animaciones)
```

donde `<cara>` es `techo`, `izquierda` o `derecha`. Con el mouse sobre una
cara: **I** cicla imágenes, **G** cicla GIFs.

### Texturas preseteadas (tecla 1)

Coloca estos archivos para que el preset funcione:

```
texturas/izquierda/imagenes/Aurora.jpg
texturas/techo/gifs/Nebula.gif
texturas/derecha/imagenes/Volcán.jpg
```

## Archivos del proyecto

- `main.py` — programa principal.
- `gen_texturas.py` — genera texturas de ejemplo (neón / 4D).
- `requirements.txt` — dependencias.
- `texturas/` — texturas por cara.
