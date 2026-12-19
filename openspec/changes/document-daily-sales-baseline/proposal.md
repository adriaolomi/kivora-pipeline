# Proposal

## Why

El ticket KIV-100 pide entender el pipeline antes de que llegue el trabajo de Finanzas (KIV-101), y hoy ni la documentación heredada ni los tests permiten fiarse de `daily_sales`. Hace falta una descripción verificada de lo que el pipeline hace hoy, defectos incluidos, que sirva de base para corregirlo después.

**Objetivo:** dejar documentado y comprobado el comportamiento actual, sin cambiarlo.

## What Changes

- Nueva spec base `daily-sales` con el comportamiento actual. Cada incumplimiento del contrato se marca como "Defecto conocido".
- Nuevo `docs/analysis.md`, que responde con evidencias a las cuatro preguntas de KIV-100.
- `CLAUDE.md` corregido: hoy cita `run.py` y `queries/`, que no existen, propone `unittest`, que ejecuta 0 tests, y afirma que los importes ya vienen en euros.
- Nuevo `AGENTS.md` breve que remite a `CLAUDE.md`.
- Sección **Respuesta** de `docs/tickets/KIV-100.md` completada.

## Out of Scope

- Cambiar `kivora/`, `sql/`, `tests/`, `tasks.py`, `data/` o `deliveries/`.
- Corregir los defectos encontrados: se documentan para cambios posteriores.
- Recibir entregas con `tasks.py deliver` y diseñar devoluciones, `daily_customer_metrics`, `rejected.csv` o `quality_report.json` (KIV-101 y KIV-102).
- Especificar `top_customers`: se analiza en `docs/analysis.md`, pero no tiene contrato.
- Configurar `.claude/` (fase 3).

## Capabilities

### New Capabilities

- `daily-sales`: ventas por día y país que se exportan a `daily_sales.csv`, tal como se calculan hoy.

### Modified Capabilities

Ninguna.

## Impact

**Ficheros que cambian:** `CLAUDE.md`, `AGENTS.md` (nuevo), `docs/analysis.md` (nuevo), `docs/tickets/KIV-100.md` y, al archivar, `openspec/specs/daily-sales/spec.md`.

**Módulos, SQL y tests analizados, sin modificarlos:**

- `kivora/`: `__main__.py`, `ingest.py`, `pipeline.py` y `check.py`
- `sql/`: `staging.sql`, `daily_sales.sql` y `top_customers.sql`
- `tests/test_pipeline.py`

**Qué ocurre hoy con los datos:** este change no incorpora datos nuevos. Con los días del 1 al 3 de septiembre de 2026, el pipeline termina sin errores y los 4 tests pasan, pero `daily_sales.csv` incumple su contrato:

| | Hoy | Según el contrato |
| --- | ---: | ---: |
| Ventas | 67 | 67 |
| Suma de `gross_amount` | 7840.72 (mezcla EUR, GBP y USD) | 7905.15 EUR |
| Ventas asignadas a un día incorrecto | 4 | 0 |
| Filas con país vacío en lugar de `UNKNOWN` | 3 | 0 |
| Filas con `gross_amount` sin dos decimales | 1 | 0 |

**Dependencias e interfaz de ejecución:** sin cambios.
