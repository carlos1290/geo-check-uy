# Fase 1 — Skeleton instalable (completada)

## Entregable

- `pyproject.toml` instalable con hatchling; runtime solo stdlib, Python ≥ 3.11.
- CLI `geo-check-uy` con subcomando `validate`, `--help` y `--version`.
- Lectura de JSON según el contrato de Fase 0: array raíz o `{"data": [...]}`,
  con registros que deben ser objetos.
- Exit codes: `0` lectura OK, `2` error de entrada/uso. El `1` queda reservado
  para errores de validación (Fase 2).
- `--format json|md` y `--output` ya están en la interfaz, pero devuelven
  `2` con el aviso de que los reportes llegan en la Fase 4.
- Tests de humo en `tests/test_cli.py` y primer commit en git.

## Cómo correrlo

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |  Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"

geo-check-uy --version
geo-check-uy validate examples/uy-valido.json
python -m pytest -q
```

## Verificación (2026-12-17, venv limpio)

- `pip install -e ".[dev]"` → instala `geo-check-uy 0.1.0.dev0`, pytest y ruff.
- `pytest -q` → **9 passed**.
- `ruff check src tests` → sin issues.
- `geo-check-uy validate examples/uy-valido.json` → exit `0`, 4 registros.
- `geo-check-uy validate examples/no-existe.json` → exit `2`, mensaje claro.

Ojo: en esta fase `examples/uy-con-errores.json` también da exit `0` (solo se
lee el JSON). Detectar sus 7 errores y 4 warnings es trabajo de las Fases 2–3.

## Pendiente para la Fase 2

- [x] Modelo de incidencias (`Issue`: registro, campo, código, severidad…)
- [x] Reglas `GEO001`–`GEO005`: obligatorios, tipos, vacíos, rango global, bbox UY
- [x] Salida por consola del detalle (resumen completo en Fase 4)
- [x] Tests por regla contra la matriz de `docs/fase-0.md`
