# Fase 2 — Reglas base GEO001–GEO005 (completada)

## Entregable

- `src/geo_check_uy/models.py`: `Issue` (registro 1-based, campo, código,
  severidad, mensaje, `record_id`, valor crudo) y `ValidationReport`
  (conteos y `exit_code(strict_warnings)`).
- `src/geo_check_uy/validator.py`: reglas GEO001–GEO005.
- Consola: detalle de incidencias por registro + línea de resumen.
  Exit `1` ante errores (las advertencias cortan solo con
  `--strict-warnings`, cuando existan en Fase 3).
- Tests por regla en `tests/test_validator.py`; tests de CLI actualizados
  en `tests/test_cli.py`.

## Reglas implementadas y decisiones finas

| Código | Qué chequea |
|---|---|
| `GEO001` | Campo obligatorio ausente o `null` (id, nombre, departamento, lat, lon) |
| `GEO002` | Tipo inválido: coordenadas no numéricas o no finitas, textos no string, `id` que no es string/entero, `codigo_postal` no string |
| `GEO003` | String vacío o solo espacios (incluye `localidad` presente) |
| `GEO004` | Lat/lon fuera del rango global ([−90, 90] / [−180, 180]) |
| `GEO005` | Coord. dentro del rango global pero fuera del bbox UY; una incidencia por coordenada |

Decisiones de borde:

- `bool` se rechaza como número/entero (True/False no son datos válidos),
  aunque en Python `bool` es subclase de `int`.
- `NaN`/`Infinity` en el JSON → `GEO002` (número no finito).
- `id` entero válido; `id` float (1.5, 1.0) → `GEO002`.
- Opcionales (`localidad`, `codigo_postal`) ausentes o `null` = sin chequeo.
- Si una coordenada cae en `GEO004`, no se emite también `GEO005` para ella.
- Bordes del bbox inclusivos: lat −35,20 y lon −53,00 son válidos.

## Fixture `examples/uy-con-errores.json` en esta fase (parcial)

Solo GEO001–GEO005: **6 errores, 0 advertencias, exit 1**.

- Registro 3: `GEO001` (falta nombre) + `GEO002` (lat string).
- Registro 4: `GEO005` ×2 (lat y lon fuera de Uruguay). En Fase 3 la
  detección de invertidas (`GEO006`) reemplaza a ambas.
- Registro 5: `GEO005` (lon −60,5).
- Registro 6: `GEO003` (nombre vacío). Sus `GEO010/011/012` son de Fase 3.
- Registros 1 y 2 sin incidencias por ahora (duplicados = Fase 3).

## Verificación (2026-12-17)

- `pytest -q` → **53 passed**.
- `ruff check src tests` → sin issues.
- `validate examples/uy-valido.json` → exit `0`, “sin incidencias”.
- `validate examples/uy-con-errores.json` → exit `1`, 6 errores listados
  por consola con registro, código y valor.

## Pendiente para la Fase 3

- [x] Normalización: aliases de campos y los 19 departamentos (`GEO010`)
- [x] `GEO006` lat/lon invertidas (reemplaza al `GEO005` del registro 4)
- [x] Duplicados: `GEO007` id, `GEO008` nombre+departamento, `GEO009` coordenadas
- [x] `GEO011` formato de código postal y `GEO012` campos desconocidos
- [x] Tests contra la matriz completa de `docs/fase-0.md` (7 errores, 4 warnings)
