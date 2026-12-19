# Fase 7 — Publicación v0.1.0 (completada)

## Resultado

| Destino | Estado |
|---|---|
| GitHub | https://github.com/carlos1290/geo-check-uy (público) |
| Release | https://github.com/carlos1290/geo-check-uy/releases/tag/v0.1.0 |
| PyPI | https://pypi.org/project/geo-check-uy/0.1.0/ |
| Tag | `v0.1.0` (anotado, pusheado) |

## Secuencia ejecutada

1. Re-verificación de nombre (2026-12-19): PyPI 404 y GitHub 0 repos →
   `geo-check-uy` disponible en ambas plataformas.
2. Release prep: versión `0.1.0` en `pyproject.toml` y `__init__.py`,
   CHANGELOG cerrado, snapshots regeneradas y workflow
   `.github/workflows/publish.yml` con Trusted Publishing.
3. `gh repo create geo-check-uy --public --source=. --remote=origin --push`
   con la cuenta `carlos1290`.
4. CI del push inicial: ✅ en Python 3.11, 3.12 y 3.13
   (run `50435597704`).
5. Tag anotado `v0.1.0` pusheado y release creado en borrador con notas
   desde el CHANGELOG.
6. El usuario configuró el *pending publisher* en PyPI con:
   proyecto `geo-check-uy`, owner `carlos1290`, repo `geo-check-uy`,
   workflow `publish.yml`, environment `pypi`.
7. Release publicado → workflow `Publish to PyPI` (run `50441344809`)
   construyó sdist y wheel y los subió con OIDC. ✅ en 25 s.
8. Smoke test final: `pip install geo-check-uy` en venv limpio.

## Verificación final

```text
pip install geo-check-uy           → exit 0
pip show geo-check-uy              → Version 0.1.0, License-Expression MIT,
                                     Requires: (ninguna)
geo-check-uy --version             → geo-check-uy 0.1.0
geo-check-uy validate uy-valido.json → exit 0, sin incidencias
```

Artefactos en PyPI: `geo_check_uy-0.1.0-py3-none-any.whl` y
`geo_check_uy-0.1.0.tar.gz`, subidos el 2026-12-19T04:06Z. Sin
vulnerabilidades informadas.

## Notas

- El primer `webfetch` a la API de PyPI devolvió 404 justo después de la
  publicación (propagación/caché). La instalación real desde PyPI funcionó y
  una consulta posterior con parámetro de caché devolvió el metadata completo.
- GitHub Actions avisa que `actions/checkout@v4` y `actions/setup-python@v5`
  apuntan a Node.js 20 y corren forzados sobre Node.js 24. Es una advertencia
  del runner, no un fallo. Queda como mejora opcional para una próxima
  versión.
- La descripción que muestra PyPI es la del README al momento del upload;
  los cambios posteriores en el repo no se reflejan retroactivamente en esa
  versión.

## Estado del proyecto

Roadmap completo (Fases 0–7). La v0.2.0 agregó entrada CSV/GeoJSON y
duplicados por cercanía con haversine (ver [`v0.2.md`](v0.2.md)). Siguen
pendientes la configuración de reglas por archivo y la actualización de
actions a versiones con Node 24.
