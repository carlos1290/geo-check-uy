# Fase 4 — Reportes consola / JSON / Markdown (completada)

## Entregable

- `src/geo_check_uy/reports/`: helper común (`build_summary`,
  `format_timestamp`, `json_safe`), `json_report.py` y `markdown_report.py`.
- `--format json|md` y `--output ARCHIVO` ahora funcionan: sin `--output`
  el texto va a stdout; con él se escribe UTF-8 a disco y se avisa por stderr.
- Exit codes sin cambios: `0` / `1` (según errores y `--strict-warnings`) /
  `2` (entrada inválida o error al escribir el archivo).
- `tests/test_reports.py`: golden tests con timestamp inyectado; tests de CLI
  para stdout, archivo y strict-warnings.
- Snapshots reproducibles: `examples/reporte-ejemplo.json` y
  `examples/reporte-ejemplo.md` (generados con timestamp fijo).

## Schema del reporte JSON

```json
{
  "metadata": {
    "herramienta": "geo-check-uy",
    "version": "0.1.0.dev0",
    "generado_en": "2026-12-18T12:00:00Z",
    "archivo": "examples/uy-con-errores.json"
  },
  "conteos": {
    "total_registros": 6,
    "registros_limpios": 1,
    "registros_con_errores": 5,
    "errores": 7,
    "advertencias": 4
  },
  "resumen_por_regla": [
    {"codigo": "GEO001", "severidad": "error", "cantidad": 1}
  ],
  "issues": [
    {
      "registro": 2,
      "id": "MV-001",
      "campo": "id",
      "codigo": "GEO007",
      "severidad": "error",
      "mensaje": "id duplicado (primero en el registro 1)",
      "valor": "MV-001"
    }
  ]
}
```

- `resumen_por_regla` incluye solo códigos presentes, ordenados por código.
- `issues` sigue el orden determinista de `validator` (registro, código, campo).
- El timestamp es inyectable en las funciones de render (`generated_at`), lo
  que permite golden tests sin depender del reloj; la CLI usa UTC real.

## Decisiones finas

- `json.dumps(..., ensure_ascii=False, indent=2, allow_nan=False)`: acentos
  legibles y JSON estricto. `json.loads` acepta `NaN`/`Infinity`, así que
  `json_safe()` convierte no finitos (y cualquier valor raro) a string de
  forma recursiva antes de serializar.
- Markdown escapa `|` como `\|` y saltos de línea como `<br>` en celdas;
  los valores se muestran como JSON compacto para no perder tipos.
- Consola se refactoringó a `_render_console()` para compartir el mismo
  texto entre stdout y `--output`; no cambió el formato que ya consumían
  los tests de Fases 2–3.

## Verificación (2026-12-18)

- `pytest -q` → **98 passed**.
- `ruff check src tests` → sin issues.
- `validate examples/uy-con-errores.json --format json` → exit `1`,
  7 errores / 4 advertencias en el JSON.
- Idem con `--format md` → exit `1`, tablas con el resumen por regla.
- `validate examples/uy-valido.json --format md --output ...` → exit `0`.
- Ruta de salida inexistente → exit `2` con mensaje claro.

## Pendiente para la Fase 5

- [x] Cobertura con pytest-cov (objetivo ≥85% en `validator`)
- [x] Casos borde: arrays vacíos, BOM, prefijo `data`, Unicode en archivo
- [x] CI en GitHub Actions: pytest + ruff en Python 3.11–3.13
- [x] LICENSE (MIT) y CHANGELOG
