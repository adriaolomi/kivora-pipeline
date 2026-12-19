# Memoria

Se completa al cerrar cada fase, antes de crear su tag. Las secciones que faltan se añaden cuando tienen contenido.

## 1. Decisiones con el agente

### Fase 1 · Entender antes de tocar (KIV-100)

| Decisión | Quién | Motivo |
| --- | --- | --- |
| Aplazar la corrección de los defectos de `daily_sales` (A6) | El agente recomendó corregirlos dentro de KIV-101; yo decidí dejarlo para más adelante | KIV-100 pide entender sin cambiar nada. El ticket ya no propone cuándo corregirlos |
| Añadir a la spec el formato de `gross_amount` (R13) | El agente lo detectó y lo dejó fuera de la spec; yo pedí anotarlo | El contrato exige dos decimales y el CSV escribe `201.0`. Aunque el valor es correcto, es un incumplimiento |
| Comprobar los tests alterando el SQL en una copia temporal | El agente | Leer un test no demuestra qué detecta. Así se vio que ninguno falla con todas las ventas en un día inventado |
| Trabajar en `develop` e integrar con pull request | Yo | Separar el trabajo con el agente de la rama principal |
| Tener un fichero de estado para retomar el trabajo tras `/clear` | Yo lo pedí; el agente propuso `docs/status.md` y cargarlo con un hook | Sin él, una sesión nueva no sabe qué toca ahora ni qué decisiones siguen abiertas |
| Obligar a escribir esta memoria antes de cada tag | Yo pedí el hook; el agente eligió cómo implementarlo | Las decisiones se olvidan si se dejan para el final. Se añadió después de `phase-1`, así que se aplica desde `phase-2` |

El resto de decisiones de la fase (A1 a A5 y D1 a D4) está en el `design.md` del change [`document-daily-sales-baseline`](../openspec/changes/archive/2026-12-19-document-daily-sales-baseline/design.md).

## 2. Configuración del agente

| Riesgo | Mecanismo | Tipo | Por qué ese tipo |
| --- | --- | --- | --- |
| Cerrar una fase sin documentar sus decisiones o con el estado sin actualizar | `.claude/hooks/check_phase_tag.py` | Hook `PreToolUse` sobre `Bash` | Una instrucción en `CLAUDE.md` se puede olvidar. Un permiso puede prohibir `git tag`, pero no comprobar el contenido de un fichero |
| Empezar una sesión sin saber qué toca, o con una idea equivocada | `.claude/hooks/session_context.py` y `docs/status.md` | Hook `SessionStart` | Con una instrucción, el agente tendría que acordarse de leer el fichero. El hook lo carga siempre, también tras `/clear` |

### Hook del tag de fase

Cuando el agente intenta crear un tag `phase-N`, el hook comprueba dos cosas en el último commit: que `docs/report.md` tiene un apartado cuyo título incluye "Fase N" y que no está vacío, y que `docs/status.md` dice que la última fase cerrada es la `N`. Si algo falla, bloquea la orden y explica al agente qué falta.

**Límites:** comprueba que el contenido existe, no que sea bueno. Solo actúa sobre las órdenes del agente, no sobre un `git tag` escrito en otra terminal, y no reconoce un nombre de tag guardado en una variable.

### Fichero de estado

`docs/status.md` recoge lo que no se puede deducir del repositorio: el siguiente paso, los pendientes y las decisiones abiertas. El hook lo carga al abrir una sesión, tras `/clear` y tras compactar, y le añade la rama, los últimos commits y los changes activos de OpenSpec, que se consultan en ese momento y por eso no caducan.

**Límites:** entre un tag y otro, que el fichero esté al día depende de que el agente siga la instrucción de `CLAUDE.md`.

## 3. Ciclo de iteración

### Fase 1

| Vuelta | Feedback | Qué cambió |
| --- | --- | --- |
| 1 | Verificación de cada tarea: comandos del análisis, citas de archivo y línea, y cifras frente a la spec | Se corrigió una cifra equivocada del agente en `docs/analysis.md`: los registros en libras o dólares son 4, 8 y 4 por día, no 5, 8 y 3 |
| 2 | Mi revisión del resultado | A6 aplazada y R13 añadido a la spec, el análisis y el ticket |

**Criterio para darla por terminada:** las 18 tareas verificadas, `openspec validate --all --strict` y los 4 tests en verde, y ningún cambio en `kivora/`, `sql/`, `tests/`, `tasks.py`, `data/` ni `deliveries/` desde el commit inicial.
