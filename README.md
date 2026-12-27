# Desregulación

[desregulacion.com](https://desregulacion.com) explica qué cambió con la desregulación en la Argentina. Podés buscar un ejemplo cotidiano, [recorrer los cambios mes a mes](https://desregulacion.com/avances/) o [preparar una propuesta](https://desregulacion.com/proponer/).

**Proyecto cívico independiente, educativo y no oficial.** No representa al Gobierno argentino ni brinda asesoramiento legal. La guía no presenta trámites ni envía propuestas al Ministerio.

## Probar el sitio

Con Python 3 instalado, desde la raíz del repositorio:

```sh
python3 -m http.server 8766 --bind 127.0.0.1
```

Abrí [la guía](http://127.0.0.1:8766/), [el tablero](http://127.0.0.1:8766/tablero.html) o [el archivo](http://127.0.0.1:8766/archivo/). Para consultar el tablero y el archivo sin conexión, descargá `index.single.html`.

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
uv run scripts/guide/test_intro.py
```

## Comunidad

[Cómo colaborar](CONTRIBUTING.md) · [Código de conducta](CODE_OF_CONDUCT.md) · [Seguridad](SECURITY.md)

## Licencia

El software original se distribuye bajo la [licencia MIT](LICENSE). Instrument Sans utiliza la [SIL Open Font License](assets/OFL.txt). Los documentos oficiales, datos, marcas y recursos de terceros conservan sus propios términos. Los íconos de los proveedores de IA identifican los servicios de sus respectivos titulares y no implican su respaldo.
