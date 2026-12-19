# Estado del proyecto

Para retomar el trabajo en una sesión nueva. Dice dónde estamos y qué toca ahora; las tareas de cada change están en OpenSpec y las decisiones ya tomadas, en [`report.md`](report.md).

- **Última fase cerrada:** 1
- **Actualizado:** 2026-12-19

## Siguiente paso

Empezar la fase 2 (KIV-101), descrita en [`assignment.md`](../assignment.md):

1. Recibir la entrega 1 con `uv run python tasks.py deliver 1` y hacer un commit solo con lo recibido.
2. Proponer el change `add-customer-metrics` con OpenSpec. La fase no permite cambios en `kivora/`, `sql/` ni `tests/`.

## Pendiente

- Cambiar el nombre de la rama `master` a `main`, que es la que pide la entrega, e integrar `develop` con un pull request. Usar un merge commit, no squash ni rebase, para que los tags `phase-N` queden en la rama principal.
- Exportar con `/export` una sesión de cada una de las fases 2, 4 y 5 en `docs/sessions/`.

## Decisiones abiertas

- Cuándo y en qué change se corrigen los defectos de `daily_sales` (R4 a R11 y R13). Aplazada en la fase 1. KIV-101 parte del mismo staging, así que conviene resolverla al especificarlo.
