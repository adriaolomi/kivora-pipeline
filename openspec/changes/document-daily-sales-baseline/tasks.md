# Tasks

Este change no tiene código ni tests nuevos. En su lugar, cada afirmación se comprueba con archivo y línea o con un comando y su salida. Las salidas de prueba van a un directorio temporal o a `output/`, nunca a `data/`.

## 1. Evidence and Analysis

- [x] 1.1 Ejecutar `uv run python tasks.py run`, `test` y `check`, y anotar las salidas en `docs/analysis.md`. Verificación: los tres terminan con código 0; `run` informa de 3 días y 68 pedidos en staging, y `test` de 4 tests superados
- [x] 1.2 Escribir en `docs/analysis.md` el recorrido paso a paso de `data/inbox/` a `output/`. Verificación: cada paso cita archivo y línea, y cada cita se ha abierto y coincide
- [x] 1.3 Documentar los defectos visibles (R4, R5 y R6) con los pedidos afectados y la comparación con el contrato. Verificación: una consulta incluida en el documento devuelve 67 ventas y 7840.72 hoy, y 67 ventas y 7905.15 EUR al aplicar el contrato
- [x] 1.4 Reproducir los defectos latentes (R7 a R11) con entradas mínimas en un directorio temporal, usando `--inbox` y `--out`, e incluir en el documento cómo repetirlo. Verificación: cada salida coincide con su escenario de la spec
- [x] 1.5 Comprobar el resto de escenarios (R1, R2, R3 y R12). Verificación: `daily_sales.csv` tiene 16 filas, K-10059 y K-10060 cuentan una vez, K-10062 no cuenta y `cmp` no encuentra diferencias entre dos ejecuciones
- [x] 1.6 Analizar `top_customers` y documentar qué defectos comparte. Verificación: cada defecto cita su línea de `sql/top_customers.sql` o `sql/staging.sql`; C004 aparece con 947.72 hoy y sumaría 871.88 EUR convertido
- [x] 1.7 Documentar qué comprueba cada uno de los 4 tests y `kivora/check.py`, y qué falta. Verificación: hay una tabla que relaciona R1 a R13 con el test que lo detectaría o con "ninguno", y explica por qué `test_gross_matches_source_total` pasa pese a R5
- [x] 1.8 Evaluar `README.md`, `docs/sources.md`, el contrato y el `CLAUDE.md` heredado. Verificación: cada afirmación falsa va acompañada del comando que la desmiente, incluidos `uv run python run.py` (el fichero no existe) y `uv run python -m unittest discover tests` (0 tests)
- [x] 1.9 Hacer commit de `docs/analysis.md` citando las tareas 1.1 a 1.8. Verificación: `git show --stat HEAD` muestra solo ese fichero y `tasks.md`

## 2. Project Instructions

- [x] 2.1 Reescribir `CLAUDE.md`: qué es el proyecto, cómo se ejecuta y se prueba, qué no se puede tocar, cuándo un trabajo está terminado, y enlaces a `docs/analysis.md` y a la spec. Verificación: todos los comandos que cita se han ejecutado con código 0, salvo `deliver` y `reset`, que solo se contrastan con `tasks.py`, y todas las rutas existen o se crean al archivar este change
- [x] 2.2 Crear `AGENTS.md` breve que remita a `CLAUDE.md`. Verificación: el enlace funciona y no repite comandos ni reglas
- [x] 2.3 Hacer commit de `CLAUDE.md` y `AGENTS.md` citando las tareas 2.1 y 2.2. Verificación: `git show --stat HEAD` muestra solo esos ficheros y `tasks.md`

## 3. Ticket Response

- [x] 3.1 Completar la sección **Respuesta** de `docs/tickets/KIV-100.md`: respuesta breve a las cuatro preguntas, enlace a `docs/analysis.md` y situación de los defectos (A6 de `design.md`). Verificación: `git diff` no muestra cambios en la petición original, y las cifras coinciden con `docs/analysis.md`
- [x] 3.2 Hacer commit del ticket citando la tarea 3.1. Verificación: `git show --stat HEAD` muestra solo el ticket y `tasks.md`

## 4. Final Checks

- [x] 4.1 Validar OpenSpec. Verificación: `openspec validate --all --strict` pasa
- [x] 4.2 Confirmar que no se ha tocado nada fuera de alcance. Verificación: `git diff --stat 8fa7afd -- kivora sql tests tasks.py data deliveries` y `git status --short -- kivora sql tests tasks.py data deliveries` salen vacíos

## 5. Review Adjustments

- [x] 5.1 Añadir R13 (formato de `gross_amount`) a la spec y a `docs/analysis.md`. Verificación: `tail -n +2 output/daily_sales.csv | grep -vE '\.[0-9]{2}$'` devuelve solo la fila de 2026-09-01 y PT, con `201.0`
- [x] 5.2 Aplazar la decisión A6 en `design.md` y en la respuesta a KIV-100. Verificación: el ticket no propone cuándo corregir los defectos, y `openspec validate --all --strict` pasa

## Workflow Follow-up

- Añadir siempre los ficheros por nombre, nunca con `git add -A`: hay ficheros personales sin seguimiento en la raíz.
- Archivar el change y comprobar que `openspec/specs/daily-sales/spec.md` conserva el Purpose y los requisitos R1 a R13.
- Volver a ejecutar `openspec validate --all --strict` y `uv run python tasks.py test`, y hacer commit del archivado.
- Crear el tag `phase-1` sobre ese último commit.
