# geo-check-uy

Una herramientita de línea de comandos para revisar datos geográficos de
Uruguay y decirte rápido dónde están los errores. Le pasás un JSON, un CSV o
un GeoJSON, y te devuelve un informe con lo que encontró: campos que faltan,
coordenadas raras, departamentos inexistentes, duplicados y códigos postales
mal escritos.

Nació de un problema bien concreto: los datasets uruguayos suelen llegar con
lat y lon invertidas, `"Montevideoo"` en vez de `"Montevideo"` o ids repetidos.
En vez de andar revisando a ojo, esto te lo marca con códigos fijos y listo.
No necesitás instalar GIS ni librerías pesadas: anda con lo que ya trae Python.

> **Estado:** v0.2.0 publicada. Está en
> [GitHub](https://github.com/carlos1290/geo-check-uy) y en
> [PyPI](https://pypi.org/project/geo-check-uy/).
> Para instalarlo: `pip install geo-check-uy` (Python 3.11 o más nuevo).

## Arrancá ya

```bash
pip install geo-check-uy

# Lo más común: mirar qué tiene el archivo
geo-check-uy validate datos.json

# Guardar el informe para un script o para una PR
geo-check-uy validate datos.json --format json --output reporte.json
geo-check-uy validate datos.json --format md   --output reporte.md

# También tragas CSV o GeoJSON (se detectan solos)
geo-check-uy validate datos.csv
geo-check-uy validate datos.geojson

# Si dos puntos están muy juntos, avisa. 50 m por defecto; 0 lo desactiva
geo-check-uy validate datos.json --nearby-threshold-m 100

# Para CI: que también corte cuando hay advertencias
geo-check-uy validate datos.json --strict-warnings
```

El código de salida es simple:

| Código | Quiere decir |
|---|---|
| `0` | Todo limpio (y sin advertencias si usaste `--strict-warnings`) |
| `1` | Encontró errores de validación |
| `2` | No pudo entrar: archivo inexistente, formato inválido o uso incorrecto |

## Probá con los ejemplos

```bash
# Este no tiene ningún problema → exit 0
geo-check-uy validate examples/uy-valido.json
# Archivo: examples/uy-valido.json
# Registros leídos: 4
# OK: sin incidencias encontradas.
# Resumen: 4 registros, 4 sin incidencias, 0 con errores, 0 errores, 0 advertencias

# Este viene con errores a propósito → exit 1
geo-check-uy validate examples/uy-con-errores.json --format md --output reporte.md
# → registro 2: id repetido, nombre repetido y coordenadas repetidas
# → registro 4: lat/lon invertidas; registro 5: fuera del bounding box
# → en total: 7 errores y 4 advertencias

# Los mismos datos limpios en otros formatos
geo-check-uy validate examples/uy-valido.csv
geo-check-uy validate examples/uy-valido.geojson
```

En PowerShell mirá `$LASTEXITCODE`; en Linux/macOS, `$?`. Si querés ver cómo
queda un informe completo, mirá
[`examples/reporte-ejemplo.md`](examples/reporte-ejemplo.md) y
[`examples/reporte-ejemplo.json`](examples/reporte-ejemplo.json).

## Qué podés meterle

| Extensión | Formato | Detalle |
|---|---|---|
| `.json` | JSON | Un array de registros o `{"data": [...]}`. Si adentro hay `Feature`/`FeatureCollection`, lo trata como GeoJSON. |
| `.csv` | CSV | Los encabezados usan los mismos nombres o aliases. `lat`/`lon` se convierten a número. Una celda vacía en un campo opcional se toma como “no viene”. |
| `.geojson` | GeoJSON | `FeatureCollection` o `Feature` con geometría `Point`. Según RFC 7946, `coordinates` va `[lon, lat]`; el resto de los datos va en `properties`. |

Si el archivo tiene otra extensión, podés forzar el formato con
`--input-format json|csv|geojson`.

Un registro JSON típico se ve así:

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

| Campo | Va? | Tipo | Aclaración |
|---|---|---|---|
| `id` | Sí | texto o número | Tiene que ser único en el dataset |
| `nombre` | Sí | texto, no vacío | |
| `departamento` | Sí | texto | Uno de los 19 departamentos |
| `lat` | Sí | número | Un string como `"-34.9"` se marca como error, con pista incluida |
| `lon` | Sí | número | Igual que `lat` |
| `localidad` | No | texto si viene | |
| `codigo_postal` | No | 5 dígitos | Formato uruguayo |

Acepta aliases para que no tengas que reescribir tus datos: `latitud` y
`latitude` valen como `lat`; `lng`, `longitud` y `longitude` como `lon`;
`dept` como `departamento`; `cp` como `codigo_postal`. Si vienen el campo y el
alias juntos, gana el campo canónico y te avisa. Los campos que no conoce
también se marcan (suelen ser un typo).

Los 19 departamentos son Artigas, Canelones, Cerro Largo, Colonia, Durazno,
Flores, Florida, Lavalleja, Maldonado, Montevideo, Paysandú, Río Negro, Rivera,
Rocha, Salto, San José, Soriano, Tacuarembó y Treinta y Tres. Compara sin
tildes, en minúsculas y sin espacios de más: `durazno` y `DURAZNO` pasan.

Sobre las coordenadas: además del rango normal (lat entre −90 y 90, lon entre
−180 y 180) exige que estén cerca de Uruguay — lat entre −35,20 y −29,90,
lon entre −58,70 y −53,00. Es una regla práctica para pillar errores de carga,
**no** un límite político: un punto en la frontera o en el Río de la Plata no
debería caer por ese chequeo.

## Qué errores detecta

Los códigos son estables, así que podés depender de ellos en tus scripts:

| Código | Qué quiere decir | Severidad |
|---|---|---|
| `GEO001` | Falta un campo obligatorio (o viene `null`) | Error |
| `GEO002` | Tipo raro: por ejemplo una coordenada como texto | Error |
| `GEO003` | Texto vacío o solo espacios | Error |
| `GEO004` | Lat/lon fuera del rango del planeta | Error |
| `GEO005` | Coordenada fuera del bounding box de Uruguay | Error |
| `GEO006` | Parece que lat y lon están invertidas (reemplaza a `GEO005` en ese registro) | Error |
| `GEO007` | `id` repetido | Error |
| `GEO008` | Nombre + departamento repetido (comparando sin tildes) | Advertencia |
| `GEO009` | Coordenadas exactamente repetidas | Advertencia |
| `GEO010` | Departamento inexistente (si puede, sugiere el más parecido) | Error |
| `GEO011` | Código postal que no tiene 5 dígitos | Advertencia |
| `GEO012` | Campo desconocido | Advertencia |
| `GEO013` | Coordenadas muy cerca de otro registro (50 m por defecto) | Advertencia |

Los duplicados de nombre y coordenadas son advertencias a propósito: dos
localidades pueden llamarse igual en un mismo departamento, o dos puntos pueden
caer en el mismo parque. La herramienta marca y decide un humano. `GEO013`
complementa a `GEO009`: `GEO009` es para coordenadas **idénticas** y `GEO013`
para las que **casi** coinciden. Si no te interesa, `--nearby-threshold-m 0`
lo apaga.

## Cómo te devuelve el resultado

- **Consola** (por defecto): uno por uno, con registro, código, campo y valor,
  y al final un resumen.
- **JSON** (`--format json`): trae `metadata` (herramienta, versión, fecha UTC
  y archivo), `conteos`, `resumen_por_regla` e `issues[]` con `registro`, `id`,
  `campo`, `codigo`, `severidad`, `mensaje` y `valor`. El orden es siempre el
  mismo: mismo archivo, mismo informe (salvo el timestamp).
- **Markdown** (`--format md`): resumen, tabla por regla y tabla de
  incidencias, listo para pegar en un issue o en un PR.

Con `--output ARCHIVO` lo escribís a disco en UTF-8; sin eso va a la pantalla.
El exit code se calcula igual en los tres casos. Los `NaN`/`Infinity` que
acepta `json.loads` se convierten en texto para que el JSON final sea válido.

## Lo que no hace

No dibuja mapas, no calcula áreas ni límites políticos, y por ahora en GeoJSON
solo entiende `Point` (si le pasás un `Polygon`, te avisa). Tampoco tiene un
archivo de configuración: los ajustes se hacen con flags. Eso está en la lista
de abajo.

## Camino recorrido

- [x] **Fase 0 — Definición:** contrato de entrada, reglas y ejemplos.
- [x] **Fase 1 — Esqueleto instalable:** CLI, `--help`, `--version`, exit codes.
- [x] **Fase 2 — Validadores base:** campos, tipos, rangos y bounding box.
- [x] **Fase 3 — Normalización uruguaya y duplicados.**
- [x] **Fase 4 — Reportes** en consola, JSON y Markdown.
- [x] **Fase 5 — Tests y calidad:** 100% de cobertura y CI.
- [x] **Fase 6 — Documentación y demo.**
- [x] **Fase 7 — Publicación v0.1.0** en GitHub y PyPI.
- [x] **v0.2.0 — CSV, GeoJSON y `GEO013`.**

Hoy tiene 149 tests, cobertura del 100% y la CI corre en Python 3.11, 3.12 y
3.13.

## Objetivos a futuro

Esto es lo que tengo ganas de hacer, en orden:

1. **Configuración por archivo (v0.3).** Que puedas dejar un `geo-check.toml`
   o `.json` con tu umbral de cercanía, tus campos obligatorios y tus reglas
   activadas, en vez de repetir flags en cada comando.
2. **Más GeoJSON.** Que banque `LineString` y `Polygon`, usando el centroide
   para comparar. Hoy solo entiende `Point`.
3. **Ir más rápido con datasets grandes.** La búsqueda de puntos cercanos hoy
   compara todos contra todos. Con un índice espacial se puede bajar bastante
   el tiempo cuando hay miles de registros.
4. **Dejar la CI impecable.** GitHub avisa que las actions apuntan a Node 20 y
   corren sobre Node 24; es inofensivo, pero prefiero actualizarlas.
5. **Seguir midiendo.** Cada versión nueva con sus tests, su release y su
   prueba final instalando desde PyPI, como venimos haciendo.

Si querés meter una mano, el repo está abierto. Lo más útil ahora sería un
issue con un dataset real que te haya dado problemas: sirve para afinar reglas
sin inventar casos.

## Desarrollo

```bash
pip install -e ".[dev]"

ruff check src tests
pytest --cov --cov-report=term-missing
```

La CI corre esos mismos comandos en las tres versiones de Python. El mínimo
exigido es 85% de cobertura; hoy está en 100%.

## Licencia

MIT, sin letra chica: [`LICENSE`](LICENSE). Los cambios por versión están en
[`CHANGELOG.md`](CHANGELOG.md).
