# Fase 3 — Normalización UY y duplicados (completada)

## Entregable

- `src/geo_check_uy/normalize.py`: aliases → campos canónicos, claves de
  texto normalizadas (tildes/mayúsculas/espacios), los 19 departamentos y
  sugerencia de departamento más cercano.
- Reglas `GEO006`–`GEO012` en `validator.py`. Con esto el catálogo v1
  (GEO001–GEO012) está completo.
- Orden de incidencias determinista: por registro y luego por código.
- Tests nuevos en `tests/test_normalize.py` y secciones por regla en
  `tests/test_validator.py`; la matriz del fixture completo en `test_cli.py`.

## Reglas nuevas y decisiones finas

| Código | Qué chequea |
|---|---|
| `GEO006` | `lat` cae en el rango de lon UY y `lon` en el de lat UY: un solo error, reemplaza al `GEO005` de ambas coordenadas |
| `GEO007` | `id` duplicado (string recortado o entero; `7` ≡ `"7"`) |
| `GEO008` | Nombre+departamento duplicado tras normalizar (`"  PÓCITOS "`/`"montevideo"` ≡ `"Pocitos"`/`"Montevideo"`) |
| `GEO009` | Coordenadas exactamente iguales (las cercanas no cuentan) |
| `GEO010` | Departamento fuera de los 19, con sugerencia si la similitud ≥ 0,75 |
| `GEO011` | `codigo_postal` presente que no cumple `[0-9]{5}` exacto |
| `GEO012` | Campo desconocido y conflicto campo-canónico vs alias (warning en ambos casos) |

Decisiones de borde:

- Aliases: `latitud`/`latitude`, `lng`/`longitud`/`longitude`, `dept`, `cp`.
  Si viene el canónico y un alias, gana el canónico y se emite `GEO012`.
  Sin canónico, gana el primer alias en orden de preferencia.
- Los mensajes de duplicado nombran al primer registro (`primero en el
  registro N`); el tercero que repite también apunta al primero.
- `GEO008`/`GEO009`/`GEO011`/`GEO012` son warnings: exit `0` salvo
  `--strict-warnings`. `GEO007` es el único duplicado que es error.
- Sugerencia de departamento con `difflib` (stdlib): “Montevideoo” →
  Montevideo (ratio 0,95); “Atlántida” no sugiere nada (ratio máx. 0,5).
- `GEO010` usa la comparación normalizada: `paysandu`, `RIO NEGRO` y
  `Treinta Y Tres` son válidos.

## Fixture `examples/uy-con-errores.json`: matriz completa de Fase 0

**7 errores, 4 advertencias, 1 registro sin incidencias, exit 1** — coincide
exacto con `docs/fase-0.md`: GEO001–GEO012 una vez cada uno, salvo GEO004
(que el fixture no ejercita; sí está en los tests unitarios) y GEO005 una
vez (solo registro 5; el 4 ahora es GEO006).

## Verificación (2026-12-17)

- `pytest -q` → **85 passed**.
- `ruff check src tests` → sin issues.
- `validate examples/uy-valido.json` → exit `0`, sin incidencias.
- `validate examples/uy-con-errores.json` → exit `1`, 11 incidencias
  listadas en orden de registro/código.
- Warning-only + `--strict-warnings` → exit `1` (test dedicado).

## Pendiente para la Fase 4

- [ ] Reportes JSON y Markdown según el schema de Fase 0
  (`--format json|md` y `--output` dejan de dar error)
- [ ] Serialización segura de valores crudos en el reporte JSON
- [ ] Orden/estructura estables = golden tests de ambos formatos
- [ ] Consola: mantener el resumen actual apoyándose en el reporte común
