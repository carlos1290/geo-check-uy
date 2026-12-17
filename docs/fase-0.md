# Fase 0 — Definición (cerrada)

Fecha de cierre: 2026-12-17. Entregable: contrato de entrada/salida y catálogo
de reglas en [`../README.md`](../README.md), más los fixtures de ejemplo.

## Decisiones cerradas

1. **Alcance geográfico estricto** en el MVP: 19 departamentos y bounding box
   de Uruguay (lat ∈ [−35,20; −29,90], lon ∈ [−58,70; −53,00]) como heurística,
   no como límite político. Configurarlo queda para v0.2.
2. **Reportes v1:** consola + JSON + Markdown. HTML queda fuera.
3. **Publicación:** GitHub público y PyPI (Trusted Publishing vía GitHub
   Actions) en la v0.1.0.
4. **Ritmo:** sin fecha; avance por hitos (Fases 0–7 del README).
5. **Runtime solo stdlib**, Python ≥ 3.11. Nada de pandas/shapely en v1.
6. **Coordenadas como string = error** (`GEO002`), sin conversión silenciosa.
7. **`GEO006` (lat/lon invertidas) reemplaza a `GEO005`** en el mismo registro:
   no se cuentan dos errores por el mismo problema.
8. **Duplicados de nombre/coordenadas = warning**; solo el `id` repetido es error.
9. **Numeración de registros 1-based** en todos los reportes (`registro`).
10. **Root inválido** (no array ni `{"data": [...]}`) → sin reporte, exit `2`.

## Verificación de nombre (2026-12-17)

- PyPI: `GET https://pypi.org/pypi/geo-check-uy/json` → **404** (no existe
  paquete publicado con ese nombre).
- GitHub: búsqueda de repositorios `geo-check-uy` → **0 resultados**.

El nombre aparece libre en ambas plataformas. Igual conviene re-verificarlo
el día de la publicación (Fase 7): un 404 hoy no reserva el nombre.

## Matriz de resultados esperados

Sirve de especificación para los tests de las Fases 2–5.

### `examples/uy-valido.json`

Sin incidencias: exit `0`, 4 registros válidos.

### `examples/uy-con-errores.json`

| Registro | Esperado |
|---|---|
| 1 | Sin incidencias (es el “original” de los duplicados) |
| 2 | `GEO007` error (id repetido), `GEO008` warning (nombre+depto normalizado: `"  pocitos "`/`"MONTEVIDEO"` ≡ registro 1), `GEO009` warning (coordenadas idénticas) |
| 3 | `GEO001` error (falta `nombre`), `GEO002` error (`lat` string) |
| 4 | `GEO006` error (lat/lon invertidas); no emite `GEO005` |
| 5 | `GEO005` error (lon −60,5 fuera de Uruguay, dentro del rango global) |
| 6 | `GEO003` error (`nombre` vacío), `GEO010` error (departamento inexistente), `GEO011` warning (`codigo_postal` `"ABC"`), `GEO012` warning (campo `deparamento`) |

Totales esperados del fixture: **7 errores, 4 warnings** → exit `1`
(también con `--strict-warnings` daría `1`).

## Pendiente para la Fase 1

- [x] `pyproject.toml` instalable (`pip install -e .`)
- [x] CLI `geo-check-uy validate` con `--help` / `--version`
- [x] Lectura de JSON y exit codes `0/1/2` (sin reglas todavía)
- [x] `.gitignore` mínimo y primer commit
