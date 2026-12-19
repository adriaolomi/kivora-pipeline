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
| Obligar a escribir esta memoria antes de cada tag | Yo pedí el hook; el agente eligió cómo implementarlo | Las decisiones se olvidan si se dejan para el final. Se añadió después de `phase-1`, así que se aplica desde `phase-2` |

El resto de decisiones de la fase (A1 a A5 y D1 a D4) está en el `design.md` del change [`document-daily-sales-baseline`](../openspec/changes/archive/2026-12-19-document-daily-sales-baseline/design.md).

## 2. Configuración del agente

| Riesgo | Mecanismo | Tipo | Por qué ese tipo |
| --- | --- | --- | --- |
| Cerrar una fase sin documentar sus decisiones | `.claude/hooks/require_phase_report.py` | Hook `PreToolUse` sobre `Bash` | Una instrucción en `CLAUDE.md` se puede olvidar. Un permiso puede prohibir `git tag`, pero no comprobar el contenido de un fichero |

**Cómo funciona:** cuando el agente intenta crear un tag `phase-N`, el hook busca en el `docs/report.md` del último commit un apartado cuyo título incluya "Fase N" y que tenga texto. Si no lo encuentra, bloquea la orden y explica al agente qué falta.

**Límites:** comprueba que el apartado existe, no que sea bueno. Solo actúa sobre las órdenes del agente, no sobre un `git tag` escrito en otra terminal, y no reconoce un nombre de tag guardado en una variable.

## 3. Ciclo de iteración

### Fase 1

| Vuelta | Feedback | Qué cambió |
| --- | --- | --- |
| 1 | Verificación de cada tarea: comandos del análisis, citas de archivo y línea, y cifras frente a la spec | Se corrigió una cifra equivocada del agente en `docs/analysis.md`: los registros en libras o dólares son 4, 8 y 4 por día, no 5, 8 y 3 |
| 2 | Mi revisión del resultado | A6 aplazada y R13 añadido a la spec, el análisis y el ticket |

**Criterio para darla por terminada:** las 18 tareas verificadas, `openspec validate --all --strict` y los 4 tests en verde, y ningún cambio en `kivora/`, `sql/`, `tests/`, `tasks.py`, `data/` ni `deliveries/` desde el commit inicial.
