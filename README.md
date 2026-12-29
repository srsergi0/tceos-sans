<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/cabecera-oscuro.png">
    <img src="imagenes/cabecera-claro.png" alt="Cartel de TCEOS Sans: TCEOS en negro y Sans en azul, con el subtítulo Tipografía de TCEOS LABS y los pesos 400, 500 y 600" width="100%">
  </picture>
</p>

<p align="center">
  <b>La tipografía de <a href="https://tceoslabs.com">TCEOS LABS</a>, en tres pesos: 400, 500 y 600.</b>
</p>

---

## Cómo se dibuja

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/idea-oscuro.png">
    <img src="imagenes/idea-claro.png" alt="La letra S con su línea central discontinua y los contornos de los pesos 400, 500 y 600 alrededor: el peso engorda la letra a ambos lados de la línea" width="720">
  </picture>
</p>

## Pesos

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/pesos-oscuro.png">
    <img src="imagenes/pesos-claro.png" alt="La frase Preferimos probarlo en TCEOS Sans, en una fila por cada peso: 400 Regular, 500 Medium y 600 SemiBold, todas al mismo tamaño" width="720">
  </picture>
</p>

## Glifos

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/glifos-oscuro.png">
    <img src="imagenes/glifos-claro.png" alt="Las letras Ag en TCEOS Sans con las líneas de altura de mayúscula (712), altura de x (528) y línea base (0), y debajo la rejilla de mayúsculas, minúsculas, ñ, cifras, vocales acentuadas, ü, ç, signos de puntuación y el euro" width="720">
  </picture>
</p>

Cubre el alfabeto latino básico, las vocales con acento agudo, grave y diéresis, la ñ, la ç, los signos ¡ y ¿, las comillas, los guiones, los puntos suspensivos, el signo de euro y los indicadores ª y º. No tiene ß, Ø ni Æ. Lo que no cubre sale con la fuente de reserva del navegador.

## Cifras

| Dato | Valor |
|---|---|
| Pesos | 400 (Regular), 500 (Medium), 600 (SemiBold) |
| Glifos | 178 en cada peso, 177 de ellos con código Unicode |
| Unidades por em | 1000 |
| Altura de x | 528 |
| Altura de mayúscula | 712 |
| Ascendente / descendente | 952 / -213 |
| Kerning | Sí, en la tabla GPOS (función `kern`) |
| Formatos | WOFF2 y TTF |

## Uso

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/uso-oscuro.png">
    <img src="imagenes/uso-claro.png" alt="La fuente en cuatro tamaños: un titular en 600, un subtítulo en 500 de 56 px, un párrafo en 400 de 32 px y un texto pequeño de 24 px" width="720">
  </picture>
</p>

## Uso en la web

La web de TCEOS LABS usa esta fuente en su texto principal:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/web-oscuro.png">
    <img src="imagenes/web-claro.png" alt="Portada de tceoslabs.com: el titular Preferimos probarlo a quedarnos con la duda, en TCEOS Sans, junto al dibujo en ASCII" width="720">
  </picture>
</p>

## Instalación

### En la web

Copia la carpeta `woff2/` y `tceos-sans.css` a tu proyecto, en la misma carpeta. Luego enlaza la hoja de estilos y usa la familia:

```html
<link rel="stylesheet" href="tceos-sans.css">
```

```css
body {
  font-family: "TCEOS Sans", "Helvetica Neue", Helvetica, Arial, sans-serif;
}
h1 {
  font-weight: 600;
}
```

El archivo `muestra/index.html` es un ejemplo completo que carga la hoja de estilos.

### En el escritorio

Instala los archivos de `ttf/`:

- **macOS:** abre el `.ttf` y pulsa *Instalar fuente* en Libro de Fuentes.
- **Windows:** selecciona los `.ttf`, pulsa el botón derecho y elige *Instalar para todos los usuarios*.
- **Linux:** copia los archivos a `~/.local/share/fonts/` y ejecuta `fc-cache -f`.

## Construir los archivos

`construccion/fuente.py` dibuja las letras y escribe los tres WOFF2 en `woff2/` y los TTF en `ttf/`. Cada letra se define por la línea central de sus trazos, y el peso decide el grosor.

```bash
pip install fonttools brotli scipy
python3 construccion/fuente.py
```

Los TTF de `ttf/` son los mismos contornos guardados en formato TTF. Se generaron a partir de los WOFF2, sin cambiar las formas.

`construccion/laminas.py` genera las imágenes de `imagenes/` (claro y oscuro) con los datos de `fuente.py` y la fuente de `woff2/`. Enmarca las capturas de `capturas/`. Necesita Chrome o Chromium; si no lo encuentra, define `CHROME` con su ruta.

```bash
python3 construccion/laminas.py
```

## Origen

Las letras no proceden de otra tipografía: el programa las construye con sus propias definiciones de trazos. Los archivos llevan su copyright (`Copyright 2026 TCEOS LABS (https://github.com/srsergi0/tceos-sans)`) y la licencia SIL Open Font License 1.1 en la tabla `name`.

## Licencia

TCEOS Sans se distribuye bajo la [SIL Open Font License 1.1](OFL.txt) (OFL). El texto íntegro está en [OFL.txt](OFL.txt).

- Puedes usar, estudiar, modificar y redistribuir la fuente, también en trabajos comerciales.
- No puedes vender la fuente por sí sola, como archivo o paquete suelto.
- Las versiones modificadas siguen bajo la OFL: no pueden publicarse con otra licencia.
