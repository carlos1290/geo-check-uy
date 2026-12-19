# geo-check-uy

Validá datos geográficos de Uruguay antes de usarlos. Le pasás un archivo
JSON, CSV o GeoJSON y te devuelve un informe con los problemas que encuentra:
campos que faltan, coordenadas fuera de lugar, departamentos inexistentes,
duplicados y códigos postales mal escritos.

Sirve para datasets que llegan con lat y lon invertidas, `"Montevideoo"` en vez
de `"Montevideo"` o ids repetidos. Funciona con Python 3.11 o más nuevo.

> Instalación: `pip install geo-check-uy`
> Código: [GitHub](https://github.com/carlos1290/geo-check-uy) ·
> Paquete: [PyPI](https://pypi.org/project/geo-check-uy/)

## Arrancá ya

Lo esencial es un solo comando:

```bash
geo-check-uy validate datos.json
```

Te imprime cada problema con su registro y un resumen al final. Todo lo demás
es opcional:

```bash
# Guardar el informe para un script o para una PR
geo-check-uy validate datos.json --format json --output informe.json
geo-check-uy validate datos.json --format md   --output informe.md

# Otros formatos de entrada (se detectan solos por la extensión)
geo-check-uy validate datos.csv
geo-check-uy validate datos.geojson

# Avisar cuando dos puntos están muy juntos (50 m por defecto)
geo-check-uy validate datos.json --nearby-threshold-m 100

# En CI: que también falle si hay advertencias
geo-check-uy validate datos.json --strict-warnings
```

El código de salida:

| Código | Quiere decir |
|---|---|
| `0` | Todo limpio (sin advertencias si usaste `--strict-warnings`) |
| `1` | Encontró errores de validación |
| `2` | No pudo entrar: archivo inexistente, contenido inválido o uso incorrecto |

En PowerShell mirá `$LASTEXITCODE`; en Linux y macOS, `$?`.

## Probá con los ejemplos

```bash
# Este no tiene problemas → sale con 0
geo-check-uy validate examples/uy-valido.json
# Archivo: examples/uy-valido.json
# Registros leídos: 4
# OK: sin incidencias encontradas.
# Resumen: 4 registros, 4 sin incidencias, 0 con errores, 0 errores, 0 advertencias

# Este viene con errores a propósito → sale con 1
geo-check-uy validate examples/uy-con-errores.json --format md --output informe.md
# Registro 2: id repetido, nombre repetido y coordenadas repetidas
# Registro 4: lat/lon invertidas
# Registro 5: coordenada fuera de Uruguay
# 7 errores y 4 advertencias en total

# Los mismos datos limpios en otros formatos
geo-check-uy validate examples/uy-valido.csv
geo-check-uy validate examples/uy-valido.geojson
```

Los informes completos están en
[`examples/reporte-ejemplo.md`](examples/reporte-ejemplo.md) y
[`examples/reporte-ejemplo.json`](examples/reporte-ejemplo.json).

## Qué le podés pasar

| Extensión | Formato | Detalle |
|---|---|---|
| `.json` | JSON | Un array de registros o `{"data": [...]}`. Si contiene `Feature` o `FeatureCollection`, lo lee como GeoJSON. |
| `.csv` | CSV | Usá los mismos nombres de campos o sus aliases. `lat` y `lon` se convierten a número. Una celda vacía en un campo opcional cuenta como ausente. |
| `.geojson` | GeoJSON | `FeatureCollection` o `Feature` con geometría `Point`. En `coordinates` va `[lon, lat]`; los datos van en `properties`. |

Si el archivo tiene otra extensión, forzá el formato con
`--input-format json|csv|geojson`.

Un registro JSON se ve así:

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

| Campo | Obligatorio | Tipo | Aclaración |
|---|---|---|---|
| `id` | Sí | texto o número | Debe ser único en el archivo |
| `nombre` | Sí | texto, no vacío | |
| `departamento` | Sí | texto | Uno de los 19 departamentos |
| `lat` | Sí | número | Un texto como `"-34.9"` se marca como error |
| `lon` | Sí | número | Igual que `lat` |
| `localidad` | No | texto si viene | |
| `codigo_postal` | No | 5 dígitos | Formato uruguayo |

Los aliases aceptados son `latitud` y `latitude` para `lat`; `lng`, `longitud`
y `longitude` para `lon`; `dept` para `departamento`; y `cp` para
`codigo_postal`. Si vienen el campo y el alias juntos, gana el campo canónico y
te avisa. Los campos que no conoce también se marcan, porque suelen ser un typo.

Los departamentos válidos son Artigas, Canelones, Cerro Largo, Colonia,
Durazno, Flores, Florida, Lavalleja, Maldonado, Montevideo, Paysandú, Río
Negro, Rivera, Rocha, Salto, San José, Soriano, Tacuarembó y Treinta y Tres.
Compara sin tildes, en minúsculas y sin espacios de más: `durazno` y
`DURAZNO` pasan.

Las coordenadas deben estar en el rango normal (lat entre −90 y 90, lon entre
−180 y 180) y cerca de Uruguay (lat entre −35,20 y −29,90, lon entre −58,70 y
−53,00). El segundo límite es una mitad práctica para detectar errores de
carga, no un límite político: un punto en la frontera o en el Río de la Plata
no debería caer por ese chequeo.

## Qué problemas detecta

Los códigos son estables, así que podés depender de ellos en tus scripts:

| Código | Problema | Severidad |
|---|---|---|
| `GEO001` | Falta un campo obligatorio o viene `null` | Error |
| `GEO002` | Tipo inesperado, por ejemplo una coordenada como texto | Error |
| `GEO003` | Texto vacío o solo espacios | Error |
| `GEO004` | Lat/lon fuera del rango del planeta | Error |
| `GEO005` | Coordenada fuera del área de Uruguay | Error |
| `GEO006` | Lat y lon parecen invertidas | Error |
| `GEO007` | `id` repetido | Error |
| `GEO008` | Nombre y departamento repetidos | Advertencia |
| `GEO009` | Coordenadas exactamente repetidas | Advertencia |
| `GEO010` | Departamento inexistente, con sugerencia si puede | Error |
| `GEO011` | Código postal sin 5 dígitos | Advertencia |
| `GEO012` | Campo desconocido | Advertencia |
| `GEO013` | Coordenadas muy cerca de otro registro | Advertencia |

`GEO008`, `GEO009` y `GEO013` son advertencias a propósito: dos lugares pueden
llamarse igual en un departamento, o dos puntos pueden caer en el mismo parque.
La herramienta marca y decidís vos. `GEO009` cubre coordenadas idénticas y
`GEO013` las que casi coinciden. Si no te interesa, apagalo con
`--nearby-threshold-m 0`.

## Cómo te devuelve el resultado

- **Consola** (por defecto): cada problema con registro, código, campo y valor,
  y un resumen al final.
- **JSON** (`--format json`): `metadata` con herramienta, versión, fecha UTC y
  archivo; `conteos`; `resumen_por_regla`; e `issues[]` con `registro`, `id`,
  `campo`, `codigo`, `severidad`, `mensaje` y `valor`.
- **Markdown** (`--format md`): resumen, tabla por regla y tabla de
  incidencias, listo para un issue o un PR.

Con `--output ARCHIVO` el informe se escribe en UTF-8. Sin eso va a la
pantalla. El orden de los problemas es siempre el mismo para el mismo archivo;
solo cambia la fecha en `metadata`.

## Cuando algo sale mal

| Lo que ves | Causa probable | Qué hacer |
|---|---|---|
| `no se encontró el archivo` | La ruta no existe | Revisá el nombre y la carpeta |
| `JSON inválido ... línea X, columna Y` | El JSON está roto | Corregí ese punto del archivo |
| `la raíz del JSON debe ser un array ...` | El JSON no es una lista de registros | Usá un array o `{"data": [...]}` |
| `no se puede detectar el formato ...` | La extensión no es conocida | Pasá `--input-format csv` (o `json`/`geojson`) |
| `GEO002` en `lat` o `lon` | La coordenada vino como texto | Pasá un número, sin comillas |
| `no se pudo escribir ...` | No hay permisos o la carpeta no existe | Elegí una ruta válida para `--output` |

## Lo que no hace

No dibuja mapas, no calcula áreas ni límites políticos y no comprueba que un
punto caiga dentro de un departamento. En GeoJSON solo lee `Point`: si le pasás
otra geometría, te avisa. Los ajustes se hacen con opciones de línea de
comando; no hay archivo de configuración.

## Desarrollo

```bash
pip install -e ".[dev]"

ruff check src tests
pytest --cov --cov-report=term-missing
```

La CI corre esos comandos en Python 3.11, 3.12 y 3.13. El mínimo de cobertura
exigido es 85%; la cobertura es del 100%. Si querés colaborar, lo más útil
es un issue con un dataset real que te haya dado problemas: sirve para afinar
reglas sin inventar casos.

## Objetivos a futuro

Estas son las mejoras previstas, sin fecha. Los cinco objetivos son la
configuración por archivo, más formatos GeoJSON, el rendimiento con archivos
grandes, la compatibilidad y una pantalla accesible. Cada uno se divide en
tareas concretas.

El orden va por dificultad, de menor a mayor. Dentro de cada nivel, primero
las de mayor impacto y después las de impacto medio. Así las primeras filas
son las que conviene hacer antes.

| # | Tarea | Objetivo | Dificultad | Impacto |
|---:|---|---|---|---|
| [#1](https://github.com/carlos1290/geo-check-uy/issues/1) | Correr los tests de regresión antes de cada publicación | Compatibilidad | Baja | Alto |
| [#2](https://github.com/carlos1290/geo-check-uy/issues/2) | Instalar desde PyPI en un entorno limpio en cada versión | Compatibilidad | Baja | Alto |
| [#3](https://github.com/carlos1290/geo-check-uy/issues/3) | Dibujar el recorrido de la pantalla: elegir archivo, ver problemas, leer qué corregir | Pantalla accesible | Baja | Alto |
| [#4](https://github.com/carlos1290/geo-check-uy/issues/4) | Definir el formato del archivo de configuración y sus valores por defecto | Configuración | Baja | Medio |
| [#5](https://github.com/carlos1290/geo-check-uy/issues/5) | Documentar un ejemplo de configuración y su prioridad frente a las opciones | Configuración | Baja | Medio |
| [#6](https://github.com/carlos1290/geo-check-uy/issues/6) | Anotar en el CHANGELOG qué cambia y qué puede romper | Compatibilidad | Baja | Medio |
| [#7](https://github.com/carlos1290/geo-check-uy/issues/7) | Medir el tiempo con un archivo grande y dejar una referencia | Rendimiento | Baja | Medio |
| [#8](https://github.com/carlos1290/geo-check-uy/issues/8) | Leer el archivo de configuración y aplicarlo al validador | Configuración | Media | Alto |
| [#9](https://github.com/carlos1290/geo-check-uy/issues/9) | Aceptar `LineString` y `Polygon` y comparar por el centroide | Más GeoJSON | Media | Alto |
| [#10](https://github.com/carlos1290/geo-check-uy/issues/10) | Comprobar que el orden de las incidencias no cambie al optimizar | Rendimiento | Media | Alto |
| [#11](https://github.com/carlos1290/geo-check-uy/issues/11) | Mantener sin cambios el formato JSON que ya funciona | Compatibilidad | Media | Alto |
| [#12](https://github.com/carlos1290/geo-check-uy/issues/12) | Hacer un prototipo de pantalla para un solo archivo | Pantalla accesible | Media | Alto |
| [#13](https://github.com/carlos1290/geo-check-uy/issues/13) | Asegurar navegación por teclado y foco visible | Pantalla accesible | Media | Alto |
| [#14](https://github.com/carlos1290/geo-check-uy/issues/14) | Ajustar contraste y textos para lectores de pantalla | Pantalla accesible | Media | Alto |
| [#15](https://github.com/carlos1290/geo-check-uy/issues/15) | Permitir que las opciones de línea de comando sobrescriban la configuración | Configuración | Media | Medio |
| [#16](https://github.com/carlos1290/geo-check-uy/issues/16) | Agregar ejemplos y pruebas con geometrías reales | Más GeoJSON | Media | Medio |
| [#17](https://github.com/carlos1290/geo-check-uy/issues/17) | Indexar coordenadas por celdas para no comparar todos contra todos | Rendimiento | Alta | Alto |
| [#18](https://github.com/carlos1290/geo-check-uy/issues/18) | Probar la pantalla con teclado y lector de pantalla | Pantalla accesible | Alta | Alto |
| [#19](https://github.com/carlos1290/geo-check-uy/issues/19) | Validar la estructura de las geometrías nuevas y avisar si están mal | Más GeoJSON | Alta | Medio |
| [#20](https://github.com/carlos1290/geo-check-uy/issues/20) | Publicar la pantalla como alternativa a la terminal | Pantalla accesible | Alta | Medio |

Las versiones y sus cambios están en [`CHANGELOG.md`](CHANGELOG.md).

## Licencia

MIT — ver [`LICENSE`](LICENSE).
