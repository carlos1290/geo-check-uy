# Fase 5 — Tests y calidad (completada)

## Entregable

- Casos borde cubiertos en `tests/test_cli.py`: array vacío, BOM UTF-8,
  contenido Unicode, error de decodificación, ruta inexistente/directorio,
  error genérico de lectura y ambos entry points (`python -m geo_check_uy`
  y `python -m geo_check_uy.cli`).
- `pytest-cov` en los extras de desarrollo y umbral `fail_under = 85` en
  `[tool.coverage.report]`.
- CI en `.github/workflows/ci.yml`: ruff + pytest con cobertura en Python
  3.11, 3.12 y 3.13.
- `LICENSE` (MIT) y `CHANGELOG.md`.

## Cobertura final

| Módulo | Cobertura |
|---|---|
| `validator.py` | 100% |
| `normalize.py` | 100% |
| `models.py` | 100% |
| `cli.py` | 100% |
| `reports/*` | 100% |
| **Total** | **100%** (419 sentencias) |

El objetivo del roadmap era ≥85% en `validator`; se superó con 100%. El
umbral global queda en 85% para no castigar futuros módulos con código de
arranque difícil de ejercitar.

## Corrección notable

El primer test de “ruta directorio” daba un falso positivo: en Windows
`Path.read_text()` sobre un directorio lanza `PermissionError`, y el mensaje
mencionaba la palabra “directorio” porque estaba en el nombre del path del
tmp. Se cambió el test para inyectar `IsADirectoryError` y verificar la rama
real; el `PermissionError` quedó como caso separado.

## Verificación (2026-12-18)

- `pytest -q --cov --cov-report=term-missing` → **106 passed**, 100%,
  “Required test coverage of 85.0% reached”.
- `ruff check src tests` → sin issues.
- `pip install -e ".[dev]"` instala pytest, pytest-cov y ruff.

## Pendiente para la Fase 6

- [x] README con demo ejecutable y salida de ejemplo ya referenciada
- [x] Verificar instalación desde sdist/wheel limpio (sin `-e`)
- [x] Revisar que `--help`, ejemplos y schema del JSON coincidan con el código
- [ ] Preparar repo público y tag v0.1.0 (Fase 7)
