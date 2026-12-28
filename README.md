<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/cabecera-oscuro.png">
    <img src="imagenes/cabecera-claro.png" alt="TCEOS Sans, con el subtítulo Tipografía de TCEOS LABS · 400, 500 y 600" width="720">
  </picture>
</p>

<p align="center">
  <b>La tipografía de <a href="https://tceoslabs.com">TCEOS LABS</a>, en tres pesos: 400, 500 y 600.</b>
</p>

---

## Pesos

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/pesos-oscuro.png">
    <img src="imagenes/pesos-claro.png" alt="Muestra de los pesos 400, 500 y 600 de TCEOS Sans" width="720">
  </picture>
</p>

## Glifos

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/glifos-oscuro.png">
    <img src="imagenes/glifos-claro.png" alt="Mayúsculas, minúsculas, ñ, cifras, vocales acentuadas, ü, ç, comillas, guiones y el signo de euro en TCEOS Sans" width="720">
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

## Uso en la web

La web de TCEOS LABS usa esta fuente en su texto principal:

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="imagenes/web-oscuro.png">
    <img src="imagenes/web-claro.png" alt="Portada de tceoslabs.com con TCEOS Sans en el titular" width="720">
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

`construccion/fuente.py` dibuja las letras y escribe los tres WOFF2 en `woff2/`. Cada letra se define por la línea central de sus trazos, y el peso decide el grosor.

```bash
pip install fonttools brotli scipy
python3 construccion/fuente.py
```

Los TTF de `ttf/` son los mismos contornos guardados en formato TTF. Se generaron a partir de los WOFF2, sin cambiar las formas.

## Origen

Las letras no proceden de otra tipografía: el programa las construye con sus propias definiciones de trazos. Los archivos no contienen ningún campo de licencia. Su campo de copyright dice `TCEOS LABS`.

## Licencia

**Por definir.** Todavía no se ha elegido una licencia para TCEOS Sans. Mientras tanto no se concede permiso para usar, copiar, modificar ni redistribuir la fuente más allá de leer este repositorio.
