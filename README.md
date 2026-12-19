# geo-check-uy

CLI en Python para validar datos geográficos de Uruguay en JSON, CSV o
GeoJSON: campos, tipos, departamentos, coordenadas, duplicados y códigos
postales. Genera un reporte legible en consola, JSON (para scripts/CI) y
Markdown (para compartir).

> **Estado:** v0.2.0 publicada — código en
> [GitHub](https://github.com/carlos1290/geo-check-uy) y paquete en
> [PyPI](https://pypi.org/project/geo-check-uy/). Instalación:
> `pip install geo-check-uy` (Python ≥ 3.11).

## Por qué

Los datasets geográficos uruguayos (localidades, servicios, puntos de interés)
suelen llegar en JSON con problemas repetidos: coordenadas invertidas,
departamentos mal escritos, ids duplicados, strings vacíos. `geo-check-uy`
detecta esos errores con reglas explícitas y códigos estables, sin obligarte a
instalar un stack GIS.

## Uso previsto

```bash
pip install geo-check-uy

# Resumen en consola (exit code según resultado)
geo-check-uy validate datos.json

# Reporte JSON / Markdown
geo-check-uy validate datos.json --format json --output reporte.json
geo-check-uy validate datos.json --format md   --output reporte.md

# Otros formatos de entrada (se detectan solos por extensión)
geo-check-uy validate datos.csv
geo-check-uy validate datos.geojson

# Duplicados cercanos: umbral por defecto 50 m, 0 desactiva GEO013
geo-check-uy validate datos.json --nearby-threshold-m 100

# Los warnings también cortan con código 1 (pensado para CI)
geo-check-uy validate datos.json --strict-warnings
```

### Códigos de salida

| Código | Significado |
|---|---|
| `0` | Sin errores (y sin warnings si `--strict-warnings`) |
| `1` | Errores de validación encontrados |
| `2` | No se pudo validar: archivo inexistente, JSON ilegible o uso incorrecto |

## Demo rápida

```bash
# Dataset limpio: no hay incidencias y termina con exit 0
geo-check-uy validate examples/uy-valido.json
# Archivo: examples/uy-valido.json
# Registros leídos: 4
# OK: sin incidencias encontradas.
# Resumen: 4 registros, 4 sin incidencias, 0 con errores, 0 errores, 0 advertencias

# Dataset con errores: exit 1 y reporte Markdown escrito en UTF-8
geo-check-uy validate examples/uy-con-errores.json --format md --output reporte.md
# → Registro 2: id duplicado + nombre duplicado + coordenadas duplicadas
# → Registro 4: lat/lon invertidas; registro 5: fuera del bbox
# → 7 errores y 4 advertencias en total

# Los mismos datos limpios en otros formatos: también dan exit 0
geo-check-uy validate examples/uy-valido.csv
geo-check-uy validate examples/uy-valido.geojson
```

En PowerShell mirá `$LASTEXITCODE`; en shells POSIX, `$?`. Las salidas
completas están en [`examples/reporte-ejemplo.md`](examples/reporte-ejemplo.md)
y [`examples/reporte-ejemplo.json`](examples/reporte-ejemplo.json).

## Contrato de entrada

### Formatos soportados

| Extensión | Formato | Detalle |
|---|---|---|
| `.json` | JSON | Array de registros o `{"data": [...]}`. Si contiene `Feature`/`FeatureCollection`, se interpreta como GeoJSON. |
| `.csv` | CSV | Encabezados con los mismos nombres/aliases; `lat`/`lon` se convierten a número. Celdas vacías en opcionales = ausentes. |
| `.geojson` | GeoJSON | `FeatureCollection` o `Feature` con geometría `Point`; `coordinates` es `[lon, lat]` (RFC 7946) y `properties` aporta el resto de campos. |

Con `--input-format json|csv|geojson` podés forzar el formato si la extensión
no coincide (por ejemplo un `.txt` con CSV).

### JSON

Array en el nivel raíz (se acepta también `{"data": [...]}`):

```json
[
  {
    "id": "MV-001",
    "nombre": "Pocitos",
    "departamento": "Montevideo",
    "localidad": "Montevideo",
    "lat": -34.9067,
    "lon": -56.1623,
    "codigo_postal": "11300"
  }
]
```

| Campo | Obligatorio | Tipo | Notas |
|---|---|---|---|
| `id` | Sí | string o número | Único en el dataset (comparado normalizado como string) |
| `nombre` | Sí | string no vacío | |
| `departamento` | Sí | string | Uno de los 19 departamentos de Uruguay |
| `lat` | Sí | número | Nunca string: `"-34.9"` es error de tipo con pista |
| `lon` | Sí | número | Nunca string |
| `localidad` | No | string no vacío si presente | |
| `codigo_postal` | No | string `^\d{5}$` si presente | Formato uruguayo de 5 dígitos |

**Aliases aceptados** (se normalizan al campo canónico): `latitud`/`latitude`
→ `lat`; `lng`/`longitud`/`longitude` → `lon`; `dept` → `departamento`;
`cp` → `codigo_postal`. Si un registro trae campo y alias a la vez, gana el
canónico y se emite warning. Campos no reconocidos → warning `GEO012`
(suele delatar un typo).

Los 19 departamentos válidos: Artigas, Canelones, Cerro Largo, Colonia,
Durazno, Flores, Florida, Lavalleja, Maldonado, Montevideo, Paysandú,
Río Negro, Rivera, Rocha, Salto, San José, Soriano, Tacuarembó y
Treinta y Tres. Se comparan normalizando tildes, mayúsculas y espacios
(`"durazno"` y `"DURAZNO"` son válidos).

**Coordenadas:** además del rango global (lat ∈ [−90, 90], lon ∈ [−180, 180])
se exige estar dentro de un bounding box uruguayo aproximado —
lat ∈ [−35,20; −29,90], lon ∈ [−58,70; −53,00]. Es una heurística para cazar
errores de carga, **no** un límite político: los puntos fronterizos o en el
Río de la Plata no deben rechazarse por este chequeo.

## Qué valida (catálogo de reglas)

Los códigos son estables: el reporte JSON y los scripts de CI pueden depender
de ellos.

| Código | Regla | Severidad |
|---|---|---|
| `GEO001` | Campo obligatorio ausente o `null` | Error |
| `GEO002` | Tipo inválido (ej. coordenada como string) | Error |
| `GEO003` | String vacío o solo espacios en campo presente | Error |
| `GEO004` | Lat/lon fuera del rango global | Error |
| `GEO005` | Coordenada fuera del bounding box de Uruguay | Error |
| `GEO006` | Posible lat/lon invertidas (patrón típico UY; reemplaza a `GEO005` en ese registro) | Error |
| `GEO007` | `id` duplicado | Error |
| `GEO008` | Nombre + departamento duplicado (tras normalizar) | Warning |
| `GEO009` | Coordenadas exactamente duplicadas | Warning |
| `GEO010` | Departamento inexistente (con sugerencia del más cercano si aplica) | Error |
| `GEO011` | Código postal presente pero no cumple `^\d{5}$` | Warning |
| `GEO012` | Campo desconocido | Warning |
| `GEO013` | Coordenadas muy cercanas a otro registro (≤ 50 m por defecto, medido con haversine) | Warning |

Sobre duplicados: `GEO008`/`GEO009` son *warnings* a propósito. Dos locales
pueden compartir nombre en un mismo departamento o coordenadas en un parque;
la herramienta marca y un humano decide. `GEO013` complementa a `GEO009`:
solo avisa cuando las coordenadas **casi** coinciden (sin incluir las
exactas). Se puede desactivar con `--nearby-threshold-m 0`.

## Formato de los reportes

- **Consola** (default): detalle por registro con código/campo/mensaje/valor
  y una línea de resumen (total / sin incidencias / con errores / errores /
  advertencias).
- **JSON** (`--format json`): `metadata` (herramienta, versión, `generado_en`
  UTC con sufijo `Z`, archivo), `conteos`, `resumen_por_regla` e `issues[]`
  con `registro` (posición 1-based), `id`, `campo`, `codigo`, `severidad`,
  `mensaje` y `valor`. Orden determinista: mismo input → mismo output salvo
  el timestamp. Ejemplo: [`examples/reporte-ejemplo.json`](examples/reporte-ejemplo.json).
- **Markdown** (`--format md`): resumen, tabla por regla y tabla de
  incidencias, listo para un issue de GitHub o un PR. Ejemplo:
  [`examples/reporte-ejemplo.md`](examples/reporte-ejemplo.md).

Con `--output ARCHIVO` el reporte se escribe a disco (UTF-8); sin él va a
stdout. En ambos casos el exit code se calcula igual. Los `NaN`/`Infinity`
que acepte `json.loads` se convierten a string en el reporte para mantener
JSON estricto.

Si el archivo no es JSON válido o la raíz no es un array/`{"data": [...]}`,
no se genera reporte: mensaje claro por consola y exit code `2`.

## Alcance

**Incluye:** validación de campos/tipos, 19 departamentos, bounding box UY,
duplicados por id/nombre/coordenadas y cercanía, códigos postales, entrada
JSON/CSV/GeoJSON, reportes consola/JSON/Markdown y exit codes para CI.
Solo stdlib de Python ≥ 3.11 en runtime.

**No incluye:** mapas ni análisis GIS, geometrías GeoJSON que no sean `Point`,
configuración de reglas por archivo (se planea para v0.3).

## Roadmap

- [x] **Fase 0 — Definición:** este contrato, catálogo de reglas y ejemplos.
- [x] **Fase 1 — Skeleton instalable:** `pyproject.toml`, CLI, `--help`,
      `--version`, exit codes.
- [x] **Fase 2 — Validadores base:** campos, tipos, rangos, bounding box.
- [x] **Fase 3 — Normalización UY y duplicados.**
- [x] **Fase 4 — Reportes** consola/JSON/Markdown.
- [x] **Fase 5 — Tests y calidad** (pytest + ruff).
- [x] **Fase 6 — Documentación y demo.**
- [x] **Fase 7 — Publicación v0.1.0:** GitHub público + PyPI.

## Ejemplos

- [`examples/uy-valido.json`](examples/uy-valido.json): dataset sin incidencias.
- [`examples/uy-con-errores.json`](examples/uy-con-errores.json): dataset con
  errores y warnings adrede; la matriz de resultados esperados está en
  [`docs/fase-0.md`](docs/fase-0.md).
- [`examples/reporte-ejemplo.json`](examples/reporte-ejemplo.json) y
  [`examples/reporte-ejemplo.md`](examples/reporte-ejemplo.md): salidas del
  dataset con errores, con fecha fija de ejemplo.

## Desarrollo

```bash
pip install -e ".[dev]"

ruff check src tests
pytest --cov --cov-report=term-missing
```

La CI corre esos mismos comandos en Python 3.11, 3.12 y 3.13. El umbral
mínimo de cobertura es 85%; hoy la cobertura real es 100%.

## Licencia

MIT — ver [`LICENSE`](LICENSE). Los cambios por versión están en
[`CHANGELOG.md`](CHANGELOG.md).
