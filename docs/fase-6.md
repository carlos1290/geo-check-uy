# Fase 6 — Documentación y demo (completada)

## Entregable

- README auditado contra el código: catálogo de reglas, aliases, schema del
  reporte JSON, exit codes, ejemplos y comandos de desarrollo.
- Demo reproducible con los fixtures del repo y las snapshots de reportes.
- Instalación verificada desde **sdist** y **wheel** en venvs limpios, sin
  `-e` y fuera del directorio del proyecto.
- `pyproject.toml` corregido: el sdist pasó a incluir tests, docs, ejemplos,
  README, CHANGELOG y LICENSE; el wheel declara `License-Expression: MIT`
  y classifiers de Python 3.11–3.13.

## Demo ejecutable

```bash
# Sin incidencias → exit 0
geo-check-uy validate examples/uy-valido.json
# Archivo: examples/uy-valido.json
# Registros leídos: 4
# OK: sin incidencias encontradas.
# Resumen: 4 registros, 4 sin incidencias, 0 con errores, 0 errores, 0 advertencias

# Con incidencias → exit 1; escribe el reporte en UTF-8
geo-check-uy validate examples/uy-con-errores.json --format md --output reporte.md

# Warning-only → exit 0, o exit 1 con --strict-warnings
```

En PowerShell el código de salida está en `$LASTEXITCODE`; en shells POSIX,
en `$?`.

## Verificación (2026-12-19)

- `python -m build` → sdist y wheel construidos con hatchling 1.33.0.
- `tar -tf dist/...tar.gz` → incluye `src/`, `tests/`, `docs/`, `examples/`,
  `README.md`, `CHANGELOG.md`, `LICENSE` y `pyproject.toml`.
- Wheel `METADATA` → `License-Expression: MIT`, classifiers y
  `Requires-Python: >=3.11`.
- Venv limpio con el wheel: `--version`, `--help`, `validate uy-valido.json`
  (exit 0) y `validate uy-con-errores.json --format json --output …`
  (exit 1, 7 errores / 4 advertencias, 11 códigos en orden determinista).
- Venv limpio con el sdist: `validate uy-valido.json` → exit 0.
- Corrección documental: el ejemplo de coordenada como string usaba un guion
  Unicode (`−34.9`); pasó a ASCII (`-34.9`) para coincidir con el JSON real.
- Sin cambios funcionales en el validador ni en los reportes.

## Nota sobre la verificación

La primera lectura del JSON generado falló por la redirección `>` de
PowerShell, que escribe UTF-16. El CLI escribía correctamente; se repitió con
`--output`, que usa UTF-8, y el JSON se leyó sin problemas.

## Pendiente para la Fase 7

- [ ] Crear el repo público en GitHub con README, LICENSE y CI ya listos
- [ ] Re-verificar disponibilidad del nombre en PyPI y GitHub
- [ ] Configurar Trusted Publishing y subir el artefacto a PyPI
- [ ] Tag `v0.1.0` y release con notas desde el CHANGELOG
- [ ] Smoke test final: `pip install geo-check-uy` desde PyPI
