# Reporte geo-check-uy

- Archivo: `uy-con-errores.json`
- Generado: 2026-12-18T12:00:00Z
- Versión: 0.1.0.dev0

## Resumen

| Métrica | Valor |
| --- | --- |
| Registros | 6 |
| Sin incidencias | 1 |
| Con errores | 5 |
| Errores | 7 |
| Advertencias | 4 |

## Resumen por regla

| Código | Severidad | Cantidad |
| --- | --- | --- |
| `GEO001` | error | 1 |
| `GEO002` | error | 1 |
| `GEO003` | error | 1 |
| `GEO005` | error | 1 |
| `GEO006` | error | 1 |
| `GEO007` | error | 1 |
| `GEO008` | warning | 1 |
| `GEO009` | warning | 1 |
| `GEO010` | error | 1 |
| `GEO011` | warning | 1 |
| `GEO012` | warning | 1 |

## Incidencias

| Registro | ID | Código | Campo | Severidad | Mensaje | Valor |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | MV-001 | `GEO007` | id | error | id duplicado (primero en el registro 1) | "MV-001" |
| 2 | MV-001 | `GEO008` | nombre | warning | nombre+departamento duplicado (primero en el registro 1) | "  pocitos " |
| 2 | MV-001 | `GEO009` |  | warning | coordenadas duplicadas (-34.9067, -56.1623) (primero en el registro 1) |  |
| 3 | CA-002 | `GEO001` | nombre | error | campo obligatorio ausente |  |
| 3 | CA-002 | `GEO002` | lat | error | lat debe ser un número JSON | "-34.7221" |
| 4 | MV-003 | `GEO006` |  | error | lat/lon parecen estar invertidas (lat=-56.1623, lon=-34.9067); probablemente deben intercambiarse |  |
| 5 | EX-004 | `GEO005` | lon | error | lon=-60.5 está fuera de Uruguay (bbox aprox. [-58.7, -53]) | "-60.5" |
| 6 | XX-005 | `GEO003` | nombre | error | nombre está vacío o solo tiene espacios | "" |
| 6 | XX-005 | `GEO010` | departamento | error | departamento inexistente: 'Atlántida' | "Atlántida" |
| 6 | XX-005 | `GEO011` | codigo_postal | warning | codigo_postal debe tener exactamente 5 dígitos | "ABC" |
| 6 | XX-005 | `GEO012` | deparamento | warning | campo desconocido: deparamento | "Montevideo" |
