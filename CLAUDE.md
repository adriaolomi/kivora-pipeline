# Kivora pipeline

Pipeline diario de ventas de una tienda online de moda. Lee las carpetas de `data/inbox/<fecha>/` (pedidos, clientes y pagos), las transforma con Python y SQLite, y escribe `daily_sales.csv` y `top_customers.csv` en `output/`.

## Comandos

```bash
uv sync                          # instala las dependencias
uv run python tasks.py setup     # comprueba el entorno
uv run python tasks.py run       # data/inbox/ -> output/
uv run python tasks.py test      # tests (pytest)
uv run python tasks.py check     # ficheros y columnas de output/
openspec validate --all --strict # valida las especificaciones
```

- `uv run python tasks.py deliver N` recibe la entrega `N` de la tienda: añade días a `data/inbox/` y un ticket. Solo se puede ejecutar una vez por entrega, así que no lo lances sin que te lo pidan.
- `uv run python tasks.py reset` borra `output/`, que se regenera con `run`.

## Dónde está cada cosa

- `kivora/ingest.py` carga los CSV sin limpiarlos, `kivora/pipeline.py` ejecuta el SQL y exporta.
- `sql/staging.sql` limpia y tipa; `sql/daily_sales.sql` y `sql/top_customers.sql` generan las tablas.
- `docs/sources.md` describe las fuentes, `docs/data-contracts/` lo que debe cumplir cada salida y `docs/tickets/` las peticiones.
- `openspec/specs/daily-sales/spec.md` describe cómo se comporta hoy `daily_sales`.
- `docs/analysis.md` contiene las evidencias, los defectos y cómo reproducirlos.

## Qué no se puede tocar

- `data/inbox/` y `deliveries/`: los problemas de los datos se resuelven en el pipeline.
- La interfaz de ejecución, con sus tres opciones y sus valores por defecto:
  `uv run python -m kivora --inbox data/inbox --reference data/reference --out output`
- Las dependencias: solo biblioteca estándar, `tzdata` y `pytest`.

## Antes de fiarte de algo

- **`daily_sales` incumple su contrato.** Suma monedas sin convertir, usa el día UTC en lugar del de Madrid y deja vacío el país desconocido. También cuenta de más con pedidos modificados, clientes que cambian y varios pagos cobrados.
- **Los tests en verde no demuestran que las cifras sean correctas.** `test_gross_matches_source_total` contradice el contrato: suma importes sin convertir y fallará cuando se corrija la conversión a euros. No lo adaptes sin consultarlo.
- "Defecto conocido" en la spec marca lo que ocurre hoy, no lo que se quiere.

## Cómo trabajar

- El pipeline se ejecutará con datos desconocidos del mismo formato: nada puede depender de los ID, fechas o importes de los datos de ejemplo.
- Documentación en español; código Python y sus comentarios en inglés.
- Añade los ficheros a cada commit por su nombre, nunca con `git add -A`.
- Al terminar cada bloque de trabajo, actualiza `docs/status.md`: siguiente paso, pendientes y decisiones abiertas. Un hook lo carga al empezar cada sesión.
- Antes de crear un tag `phase-N`, añade a `docs/report.md` un apartado "Fase N" con las decisiones y las vueltas de la fase, pon `N` como última fase cerrada en `docs/status.md` y haz commit. Un hook bloquea el tag si falta algo.

## Cuándo está terminado un trabajo

1. `run`, `test` y `check` terminan con código 0.
2. La salida cumple el contrato en lo que toca el cambio, comprobado con cifras concretas.
3. Cada comportamiento nuevo o corregido tiene un test que falla con el código anterior.
4. La spec y la documentación afectadas están actualizadas, y `openspec validate --all --strict` pasa.
5. `git status` no muestra cambios en `data/inbox/` ni en `deliveries/`, salvo los días que añade `deliver`.
