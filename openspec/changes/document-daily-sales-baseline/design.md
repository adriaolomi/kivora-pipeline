# Design

## Context

Motivación en `proposal.md`. Condicionan el enfoque tres hechos:

- La fase 1 se cierra sin cambios en `kivora/`, `sql/` ni `tests/`, así que un test en verde no puede ser la prueba de lo que se afirma.
- `daily_sales` ya incumple su contrato con los datos actuales y tiene otros defectos que esos datos no activan.
- KIV-101 partirá del mismo staging, por lo que heredaría los defectos R4 a R11 y R13 si nadie los conoce.

## Goals / Non-Goals

**Goals:**

- Que cada afirmación se pueda repetir con un comando o localizar por archivo y línea.
- Que los cambios posteriores puedan corregir cada defecto modificando un solo requisito.

**Non-Goals:**

- Decidir cómo se corregirá cada defecto.

## Decisions

**D1. Un change de OpenSpec en lugar de escribir la spec directamente.** Deja rastro de la propuesta, las decisiones y las tareas, y al archivarlo se crea la spec base. La alternativa, escribir a mano `openspec/specs/daily-sales/spec.md`, es más corta, pero no deja constancia de cómo se verificó.

**D2. Un requisito por comportamiento.** Cada defecto ocupa su propio requisito (R4 a R11 y R13). La alternativa de un único requisito con la lista de defectos obligaría a reescribirlo entero con cada corrección.

**D3. Los defectos latentes se reproducen con carpetas de entrada temporales.** Se crea una entrada mínima fuera del repositorio y se lanza el pipeline con `--inbox` y `--out`. Se descarta añadir tests, porque la fase no permite tocar `tests/`.

**D4. Cada documento tiene un papel.** La spec dice qué hace `daily_sales`; `docs/analysis.md` contiene las evidencias, `top_customers`, los tests y la documentación; `CLAUDE.md` contiene solo lo necesario para trabajar; `AGENTS.md` remite a `CLAUDE.md`.

## Clarifications

**A1. ¿La spec base describe lo que hay o lo que debería haber?**
- Opciones: (a) comportamiento actual; (b) comportamiento del contrato.
- Decisión: (a). Se refleja en R1 a R13.
- Motivo: `assignment.md` pide documentar cómo funciona hoy, "defectos incluidos". Lo deseado ya está en el contrato.

**A2. ¿Cómo se distingue un defecto de un comportamiento correcto?**
- Opciones: (a) marca en el propio requisito; (b) solo en `docs/analysis.md`; (c) no incluirlo en la spec.
- Decisión: (a), con la cláusula incumplida y la causa. Se refleja en R4 a R11 y R13.
- Motivo: un `SHALL` sin marca se podría leer como comportamiento deseado.

**A3. ¿Se incluyen los defectos que los datos actuales no activan?**
- Opciones: (a) sí, como latentes y con ejemplos sintéticos; (b) solo los visibles.
- Decisión: (a). Se refleja en R7 a R11.
- Motivo: `docs/sources.md` avisa de que los pedidos se reenvían modificados y de que un pedido puede tener varios pagos. El pipeline se ejecutará con datos desconocidos.

**A4. ¿Qué se hace con `test_gross_matches_source_total`?**
- Opciones: (a) documentarlo sin tocarlo; (b) corregirlo ya.
- Decisión: (a), en `docs/analysis.md`.
- Motivo: contradice el contrato, porque suma importes sin convertir (`tests/test_pipeline.py:73`), pero la fase no permite cambiar tests. Su corrección debe ir junto a la de R5.

**A5. ¿Qué debe pasar con un importe vacío o un pedido sin cliente?**
- Opciones: (a) rechazar e informar; (b) mantener el comportamiento actual.
- Decisión: solo se documenta lo que ocurre hoy, en R10 y R11.
- Motivo: el contrato no lo define de forma expresa y la decisión corresponde a KIV-101, que introduce `rejected.csv`.

**A6. ¿Quién corrige los defectos de `daily_sales`, y cuándo?** _Aplazada._
- Opciones: (a) dentro del change de KIV-101; (b) en un change propio; (c) no corregirlos.
- Decisión: se aplaza. Este change no corrige nada, y quién corrige los defectos y cuándo se decidirá más adelante.
- Motivo: KIV-100 pide entender sin cambiar nada, y la elección no altera los artefactos de este change. Al decidirlo habrá que tener en cuenta que KIV-101 parte del mismo staging, y que dos tablas con cifras de venta distintas no cuadrarían.

## Risks / Trade-offs

- [Alguien implementa un "Defecto conocido" como si fuera deseado] → Marca en cada requisito y aviso en el Purpose de la spec.
- [Las referencias a archivo y línea caducan al cambiar el código] → Cada corrección modifica el requisito completo y elimina su referencia.
- [Las cifras de los escenarios cambian al recibir nuevas entregas] → Los escenarios con totales indican los días exactos a los que se refieren.
- [`CLAUDE.md` vuelve a quedar obsoleto] → Se mantiene corto y solo cita comandos ejecutados durante el change.
