# Desregulación

[desregulacion.com](https://desregulacion.com) explica qué cambió con la desregulación en la Argentina. Podés buscar un ejemplo cotidiano, [recorrer los cambios mes a mes](https://desregulacion.com/avances/) o [preparar una propuesta](https://desregulacion.com/proponer/).

**Proyecto cívico independiente, educativo y no oficial.** No representa al Gobierno argentino ni brinda asesoramiento legal. La guía no presenta trámites ni envía propuestas al Ministerio.

## Probar el sitio

Con Python 3 instalado, desde la raíz del repositorio:

```sh
python3 -m http.server 8766 --bind 127.0.0.1
```

Abrí [la guía](http://127.0.0.1:8766/), [el tablero](http://127.0.0.1:8766/tablero.html) o [el archivo](http://127.0.0.1:8766/archivo/). Para consultar el tablero y el archivo sin conexión, descargá `index.single.html`.

## Idiomas de la guía

La guía se abre en español. Usá el selector ES/EN o `?lang=en` para leerla en inglés (`?lang=es` para volver). Por ejemplo: `/avances/?mes=2026-07&lang=en`, `/?lang=en#buscar` y `/proponer/?lang=en`. El cambio de idioma funciona en la página, sin guardar el relato ni incorporarlo al enlace. No hay servicios externos de traducción.

Las explicaciones en inglés se editan en `scripts/guide/stories.en.json`, por ID estable. Para un ejemplo nuevo, agregá también sus palabras de búsqueda, el texto alternativo y, si corresponde, el ejemplo breve. Las etiquetas están en `scripts/guide/ui.en.json` y las frases dinámicas en `scripts/guide/guide.tmpl`. Conservá los identificadores, las fuentes, la diferencia entre publicación y vigencia y los límites de cada medida en ambos idiomas.

El tablero, el archivo, el HTML sin conexión, las fuentes originales, las vistas sin JavaScript y las tarjetas de enlace para redes sociales se mantienen en español. Las explicaciones en inglés no son traducciones oficiales.

## Desarrollo

El sitio es estático. Los datos están en `data/`. Editá `scripts/guide/guide.tmpl` para cambiar la guía y `tablero.html` para cambiar el tablero. Los textos de los asistentes de participación se generan desde `prompts/participacion.md`.

Para regenerar la guía necesitás Python 3.11 o posterior, `uv`, Chromium y `rsvg-convert`. Si cambiaste las plantillas o los datos, ejecutá:

```sh
python3 scripts/build_prompts.py
uv run scripts/guide/build.py
python3 scripts/build_single.py
```

Para verificar los archivos y probar la navegación:

```sh
python3 scripts/check_data.py
python3 scripts/build_prompts.py --check
python3 scripts/build_single.py --check
uv run scripts/guide/test_guide.py
uv run scripts/guide/test_language.py
uv run scripts/guide/test_intro.py
```

## Privacidad de las métricas

Solo en `desregulacion.com` contamos cargas, clics en las tres opciones iniciales y en el botón para compartir una ficha. Guardamos totales diarios separados por país aproximado, tipo de dispositivo, canal de origen y acción. No usamos cookies ni identificadores para estas métricas. Cloudflare procesa la conexión; los contadores no guardan IP, URL, búsquedas, propuestas ni historiales individuales. Con GPC o Do Not Track no se envían métricas. La versión portátil no incluye el contador. La primera inserción de cada día descarta los totales de más de 90 días.

## Comunidad

[Cómo colaborar](CONTRIBUTING.md) · [Código de conducta](CODE_OF_CONDUCT.md) · [Seguridad](SECURITY.md)

## Licencia

El software original se distribuye bajo la [licencia MIT](LICENSE). Instrument Sans utiliza la [SIL Open Font License](assets/OFL.txt). Los documentos oficiales, datos, marcas y recursos de terceros conservan sus propios términos. Los íconos de los proveedores de IA identifican los servicios de sus respectivos titulares y no implican su respaldo.

## Vista previa animada

La portada y el índice de temas comparten el video. Cada historia conserva su propia imagen.

Para volver a generar el video de seis segundos, ejecutá `uv run scripts/share_motion.py` con Chromium y FFmpeg instalados. Los clientes que no leen `og:video` pueden usar la imagen JPEG de `og:image`.
