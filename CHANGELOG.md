# Changelog

Todos los cambios notables de este proyecto se documentan acá. El formato
sigue [Keep a Changelog](https://keepachangelog.com/es-AR/1.1.0/) y el
proyecto adopta [Versionado Semántico](https://semver.org/lang/es/).

## [0.2.0] — 2026-12-19

### Agregado

- Lectura de CSV y GeoJSON con detección automática por extensión y,
  en `.json`, por contenido (`Feature`/`FeatureCollection`). Opción
  `--input-format` para forzar el formato.
- Regla `GEO013`: duplicados por cercanía usando haversine, con umbral
  de 50 m por defecto y `--nearby-threshold-m METROS` (0 la desactiva).
- Ejemplos `uy-valido.csv` y `uy-valido.geojson`.
- 43 tests nuevos; cobertura total del 100%.

### Cambiado

- `GEO009` sigue marcando solo coordenadas exactamente iguales; `GEO013`
  no se solapa con él.
- Las celdas vacías de campos opcionales en CSV se tratan como ausentes.

## [0.1.0] — 2026-12-19

### Agregado

- CLI `geo-check-uy validate` con lectura de JSON (array raíz o `{"data": [...]}`),
  exit codes `0` (OK), `1` (errores de validación) y `2` (entrada/uso inválido).
- Catálogo completo de reglas `GEO001`–`GEO012`: campos obligatorios, tipos,
  strings vacíos, rangos globales, bounding box de Uruguay, lat/lon invertidas,
  duplicados de id/nombre/coordenadas, 19 departamentos, códigos postales y
  campos desconocidos.
- Normalización de aliases (`latitud`, `lng`, `dept`, `cp`, …) y de texto sin
  tildes/mayúsculas para comparar departamentos y duplicados.
- Reportes en consola, JSON y Markdown, con `--format` y `--output`; el JSON
  usa claves estables y orden determinista.
- `--strict-warnings` para que las advertencias también devuelvan exit `1`.
- Tests unitarios y de CLI con cobertura del 100%, CI con ruff y pytest en
  Python 3.11, 3.12 y 3.13.
- Licencia MIT.

## [0.1.0.dev0] — 2026-12-17

- Hito interno de desarrollo: paquete instalable y primeras fases del roadmap.
  Primera versión pública planificada: `0.1.0` (Fase 7).
