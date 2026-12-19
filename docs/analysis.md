# Análisis del pipeline de ventas

Respuesta con evidencias a [KIV-100](tickets/KIV-100.md). Describe el comportamiento con los días 2026-09-01 a 2026-09-03 de `data/inbox/`, sin ningún cambio en el código. Los identificadores R1 a R13 son los requisitos de la spec `daily-sales` de OpenSpec.

**En resumen:** el pipeline se ejecuta sin errores y sus tests pasan, pero `daily_sales.csv` no cumple su contrato. Suma libras y dólares como si fueran euros, asigna 4 ventas a un día incorrecto y deja el país vacío en lugar de `UNKNOWN`. Además, hay cinco defectos que los datos actuales no activan, pero que aparecerán con pedidos modificados, clientes que cambian o pagos repetidos.

Todos los comandos se lanzan desde la raíz del repositorio. Los que usan `<<'EOF'` necesitan bash o zsh.

## 1. Estado de partida

| Comando | Código de salida | Resultado |
| --- | ---: | --- |
| `uv run python tasks.py run` | 0 | `Días procesados: 3 (2026-09-01 .. 2026-09-03)`, `Pedidos en staging: 68` |
| `uv run python tasks.py test` | 0 | `4 passed` |
| `uv run python tasks.py check` | 0 | `OK: output/ tiene los ficheros y columnas esperados` |

## 2. Qué hace el pipeline, paso a paso

1. **Entrada.** `tasks.py run` lanza `python -m kivora` (`tasks.py:42-44`). Las opciones `--inbox`, `--reference` y `--out` tienen como valores por defecto `data/inbox`, `data/reference` y `output` (`kivora/__main__.py:19-24`).
2. **Base de datos nueva.** Cada ejecución borra `warehouse.db` de la carpeta de salida y lo crea de nuevo (`kivora/pipeline.py:29-32`). No queda estado de ejecuciones anteriores.
3. **Carga de las entregas.** Recorre las carpetas de día en orden alfabético (`kivora/ingest.py:23`) y carga `orders.csv`, `customers.csv` y `payments.csv` en tablas `raw_*`, todo como texto (`kivora/ingest.py:16`) y con la carpeta de origen en `_day` (`kivora/ingest.py:30`). Si falta un fichero, lo omite sin avisar (`kivora/ingest.py:27-28`).
4. **Carga de los tipos de cambio** en `ref_fx_rates` (`kivora/ingest.py:37-42`). Ningún SQL usa después esa tabla: `grep -rn fx_rates sql` no devuelve nada.
5. **Staging** (`sql/staging.sql`). Los scripts SQL se ejecutan en el orden de `kivora/pipeline.py:13`.
   - `stg_orders`: elimina duplicados exactos (línea 6), convierte el importe a número (línea 13) y obtiene el día de los 10 primeros caracteres de `created_at` (línea 14). De 70 registros quedan 68.
   - `stg_customers`: elimina duplicados exactos (línea 19).
   - `stg_payments`: convierte el importe (línea 34) y no elimina duplicados (línea 28).
6. **`daily_sales`** (`sql/daily_sales.sql`). Une cada pedido con sus pagos `captured` (líneas 12-14) y con su cliente (líneas 15-16), descarta los cancelados (línea 17), y cuenta y suma por día y país (líneas 9, 10 y 18).
7. **`top_customers`** (`sql/top_customers.sql`). Hace lo mismo por cliente, sin unir con la tabla de clientes, y se queda con los 10 de mayor importe (líneas 14-16).
8. **Exportación.** Escribe ambas tablas en CSV (`kivora/pipeline.py:38-39`) e imprime el resumen (`kivora/pipeline.py:43-45`).

## 3. `daily_sales` frente a su contrato

### 3.1 Defectos visibles con los datos actuales

| | Hoy | Según el contrato |
| --- | ---: | ---: |
| Ventas | 67 | 67 |
| Suma de `gross_amount` | 7840.72 (mezcla de monedas) | 7905.15 EUR |
| Ventas en un día incorrecto | 4 | 0 |
| Filas con el país vacío | 3 | 0 |
| Filas con `gross_amount` sin dos decimales | 1 | 0 |

**R4. El día se calcula en UTC, no en `Europe/Madrid`** (`sql/staging.sql:14`). En septiembre Madrid va dos horas por delante, así que las ventas creadas a partir de las 22:00 UTC quedan en el día anterior:

| Pedido | Cliente | `created_at` | Importe | Día hoy | Día correcto |
| --- | --- | --- | ---: | --- | --- |
| K-10053 | C003 (ES) | `2026-09-01T22:10:55Z` | 107.92 EUR | 2026-09-01 | 2026-09-02 |
| K-10054 | C004 (US) | `2026-09-01T23:35:33Z` | 136.57 USD | 2026-09-01 | 2026-09-02 |
| K-10055 | C016 (ES) | `2026-09-02T22:47:11Z` | 104.83 EUR | 2026-09-02 | 2026-09-03 |
| K-10056 | C008 (GB) | `2026-09-03T23:05:49Z` | 91.34 GBP | 2026-09-03 | 2026-09-04 |

Con K-10056 bien asignado, la salida tendría una fila de 2026-09-04 que hoy no existe.

**R5. Los importes no se convierten a euros** (`sql/daily_sales.sql:10`). Afecta a 15 de las 67 ventas:

| Moneda | Ventas | Suma original | En EUR |
| --- | ---: | ---: | ---: |
| EUR | 52 | 6067.91 | 6067.91 |
| GBP | 8 | 825.09 | 965.36 |
| USD | 7 | 947.72 | 871.88 |
| **Total** | **67** | **7840.72** | **7905.15** |

La diferencia total es de solo 64.43 porque los errores se compensan: las libras cuentan de menos (−140.27) y los dólares de más (+75.84). Por fila el error es mayor: 2026-09-01 y GB muestra 325.25 en lugar de 380.54 EUR.

**R6. El país vacío no se sustituye por `UNKNOWN`** (`sql/staging.sql:22` y `sql/daily_sales.sql:8`). Afecta a los clientes C007 y C019, con 5 ventas en 3 filas:

| Día | Pedidos | Ventas | `gross_amount` |
| --- | --- | ---: | ---: |
| 2026-09-01 | K-10005, K-10009, K-10066 | 3 | 314.95 |
| 2026-09-02 | K-10032 | 1 | 173.58 |
| 2026-09-03 | K-10067 | 1 | 81.25 |

**R13. `gross_amount` no siempre tiene dos decimales** (`sql/daily_sales.sql:10` y `kivora/pipeline.py:23`). `ROUND` redondea el valor, pero no fija el formato, y los ceros finales se pierden al exportar. El valor es correcto. Hoy afecta a una fila, la de K-10013 (201.00 EUR):

```bash
tail -n +2 output/daily_sales.csv | grep -vE '\.[0-9]{2}$'
```

```text
2026-09-01,PT,1,201.0
```

### 3.2 Consulta que lo demuestra

Necesita la base de datos que deja `uv run python tasks.py run`. La tabla `sales` aplica el contrato: última versión de cada pedido, una fila por venta, día en Madrid y conversión a euros.

```bash
uv run python - <<'EOF'
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

conn = sqlite3.connect("output/warehouse.db")
MADRID = ZoneInfo("Europe/Madrid")
conn.create_function("madrid_day", 1, lambda ts: datetime.fromisoformat(
    ts.replace("Z", "+00:00")).astimezone(MADRID).date().isoformat())

print("today:   ", conn.execute(
    "SELECT SUM(orders_count), ROUND(SUM(gross_amount), 2) FROM daily_sales").fetchone())

conn.execute("""
CREATE TEMP TABLE sales AS
WITH o AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC, _day DESC) n
           FROM raw_orders),
     c AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY _day DESC, rowid DESC) n
           FROM raw_customers)
SELECT o.order_id, o.customer_id, o.created_at, o.currency, o.total_amount,
       substr(o.created_at, 1, 10) AS utc_day, madrid_day(o.created_at) AS sales_date,
       COALESCE(NULLIF(c.country, ''), 'UNKNOWN') AS country,
       ROUND(o.total_amount * f.rate_to_eur, 2) AS eur
FROM o JOIN ref_fx_rates f USING (currency)
LEFT JOIN c ON c.customer_id = o.customer_id AND c.n = 1
WHERE o.n = 1 AND o.status <> 'cancelled'
  AND EXISTS (SELECT 1 FROM raw_payments p WHERE p.order_id = o.order_id AND p.status = 'captured')
""")
print("contract:", conn.execute("SELECT COUNT(*), ROUND(SUM(eur), 2) FROM sales").fetchone())
for title, sql in {
    "by currency": "SELECT currency, COUNT(*), ROUND(SUM(total_amount), 2), ROUND(SUM(eur), 2) FROM sales GROUP BY 1",
    "wrong day": "SELECT order_id, customer_id, country, created_at, sales_date, total_amount, currency FROM sales WHERE utc_day <> sales_date ORDER BY 1",
    "no country": "SELECT order_id, customer_id, utc_day, sales_date, total_amount, currency FROM sales WHERE country = 'UNKNOWN' ORDER BY 1",
    "contract rows": "SELECT sales_date, country, COUNT(*), ROUND(SUM(eur), 2) FROM sales GROUP BY 1, 2 ORDER BY 1, 2",
    "top customers in EUR": "SELECT customer_id, COUNT(*), ROUND(SUM(eur), 2) e FROM sales GROUP BY 1 ORDER BY e DESC, 1 LIMIT 12",
}.items():
    print(f"-- {title}")
    for row in conn.execute(sql):
        print(*row, sep=" | ")
EOF
```

Las dos primeras líneas de la salida son:

```text
today:    (67, 7840.72)
contract: (67, 7905.15)
```

### 3.3 Defectos latentes

Los datos actuales no los activan: no hay pedidos con varias versiones, clientes modificados, pagos repetidos, pedidos sin cliente, monedas desconocidas ni importes vacíos. [`sources.md`](sources.md) sí anuncia algunos de esos casos: pedidos reenviados con cambios (líneas 25-26), modificaciones de clientes (línea 37) y varios pagos por pedido (línea 50).

Cada caso parte de una venta de 10.00 EUR de un cliente de ES:

| | Entrada | Hoy en `daily_sales` | Esperado | Causa |
| --- | --- | --- | --- | --- |
| R7 | El pedido se reenvía con 12.00 EUR | 2 ventas, 22.00 | 1 venta, 12.00 | `sql/staging.sql:6` |
| R7 | El pedido se reenvía cancelado | 1 venta, 10.00 | Ninguna | `sql/staging.sql:6` |
| R8 | El cliente pasa de ES a FR | 1 venta en ES y otra en FR | 1 venta | `sql/staging.sql:19`, `sql/daily_sales.sql:15` |
| R9 | Dos pagos `captured` distintos | 2 ventas, 20.00 | 1 venta, 10.00 | `sql/daily_sales.sql:12` |
| R9 | El mismo pago recibido dos veces | 2 ventas, 20.00 | 1 venta, 10.00 | `sql/daily_sales.sql:12`, `sql/staging.sql:28` |
| R10 | Cliente inexistente o vacío | Desaparece sin aviso | Sin definir | `sql/daily_sales.sql:15` |
| R11 | Moneda CHF, sin tipo de cambio | 1 venta, 10.0, sin aviso | No usarla e informar | `sql/daily_sales.sql:10` |
| R11 | Importe vacío | 1 venta, 0.0, sin aviso | Sin definir | `sql/staging.sql:13` |

"Sin definir" significa que el contrato no concreta el tratamiento. Con R10, en todo caso, se rompe su garantía de que la suma de las filas coincide con la suma de las ventas.

Este script reproduce todos los casos. Crea las entradas en un directorio temporal y lo borra al terminar:

```bash
uv run python - <<'EOF'
import csv, subprocess, sys, tempfile
from pathlib import Path

ORDER = dict(order_id="K-1", customer_id="C1", created_at="2026-09-01T10:00:00Z",
             updated_at="2026-09-01T10:00:00Z", status="confirmed", currency="EUR", total_amount="10.00")
PAYMENT = dict(payment_id="P-1", order_id="K-1", paid_at="2026-09-01T10:01:00Z",
               method="card", status="captured", amount="10.00")
CUSTOMER = dict(customer_id="C1", name="Ana", country="ES", signup_date="2025-01-01")
LATER = "2026-09-01T12:00:00Z"

# name: (orders, payments, customers)
CASES = {
    "R2 cancelled": ([ORDER | {"status": "cancelled"}], [PAYMENT], [CUSTOMER]),
    "R7 new amount": ([ORDER, ORDER | {"updated_at": LATER, "total_amount": "12.00"}], [PAYMENT], [CUSTOMER]),
    "R7 cancelled later": ([ORDER, ORDER | {"updated_at": LATER, "status": "cancelled"}], [PAYMENT], [CUSTOMER]),
    "R8 customer moves": ([ORDER], [PAYMENT], [CUSTOMER, CUSTOMER | {"country": "FR"}]),
    "R9 two payments": ([ORDER], [PAYMENT, PAYMENT | {"payment_id": "P-2"}], [CUSTOMER]),
    "R9 payment resent": ([ORDER], [PAYMENT, PAYMENT], [CUSTOMER]),
    "R10 unknown customer": ([ORDER | {"customer_id": "C9"}], [PAYMENT], [CUSTOMER]),
    "R10 empty customer": ([ORDER | {"customer_id": ""}], [PAYMENT], [CUSTOMER]),
    "R11 CHF": ([ORDER | {"currency": "CHF"}], [PAYMENT], [CUSTOMER]),
    "R11 empty amount": ([ORDER | {"total_amount": ""}], [PAYMENT], [CUSTOMER]),
}

with tempfile.TemporaryDirectory() as tmp:
    for i, (name, tables) in enumerate(CASES.items()):
        inbox, out = Path(tmp, str(i), "inbox"), Path(tmp, str(i), "out")
        day = inbox / "2026-09-01"
        day.mkdir(parents=True)
        for table, rows in zip(("orders", "payments", "customers"), tables):
            with open(day / f"{table}.csv", "w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        result = subprocess.run([sys.executable, "-m", "kivora", "--inbox", inbox, "--out", out],
                                capture_output=True, text=True)
        sales, top = ((out / f"{t}.csv").read_text().splitlines()[1:] for t in ("daily_sales", "top_customers"))
        print(f"{name:21} exit={result.returncode} stderr={result.stderr!r} daily_sales={sales} top_customers={top}")
EOF
```

En todos los casos el código de salida es 0 y `stderr` queda vacío. La salida, sin esas dos columnas, es:

```text
R2 cancelled          daily_sales=[] top_customers=[]
R7 new amount         daily_sales=['2026-09-01,ES,2,22.0'] top_customers=['C1,2,22.0']
R7 cancelled later    daily_sales=['2026-09-01,ES,1,10.0'] top_customers=['C1,1,10.0']
R8 customer moves     daily_sales=['2026-09-01,ES,1,10.0', '2026-09-01,FR,1,10.0'] top_customers=['C1,1,10.0']
R9 two payments       daily_sales=['2026-09-01,ES,2,20.0'] top_customers=['C1,2,20.0']
R9 payment resent     daily_sales=['2026-09-01,ES,2,20.0'] top_customers=['C1,2,20.0']
R10 unknown customer  daily_sales=[] top_customers=['C9,1,10.0']
R10 empty customer    daily_sales=[] top_customers=[',1,10.0']
R11 CHF               daily_sales=['2026-09-01,ES,1,10.0'] top_customers=['C1,1,10.0']
R11 empty amount      daily_sales=['2026-09-01,ES,1,0.0'] top_customers=['C1,1,0.0']
```

### 3.4 Lo que sí cumple

| | Comprobación | Resultado |
| --- | --- | --- |
| R1 | Filas de `daily_sales.csv` | 16, sin contar la cabecera; una por día y país, en orden |
| R2 | K-10062, con sus dos pagos en `failed` | No cuenta |
| R2 | K-10008, con un pago `failed` y otro `captured` | Cuenta una vez, 126.37 |
| R2 | Pedido cancelado (caso `R2 cancelled` del script anterior) | No cuenta |
| R3 | K-10059, duplicado en 2026-09-01 | Cuenta una vez, 45.90 |
| R3 | K-10060, recibido el 2026-09-02 y el 2026-09-03 | Cuenta una vez, en 2026-09-02 |
| R12 | `cmp` entre dos ejecuciones | Sin diferencias |

R2 y R3 se comprueban con los mismos joins que `sql/daily_sales.sql`, después de `tasks.py run`:

```bash
uv run python - <<'EOF'
import sqlite3

conn = sqlite3.connect("output/warehouse.db")
print("rows:", conn.execute("SELECT COUNT(*) FROM daily_sales").fetchone()[0])
for order_id in ("K-10008", "K-10059", "K-10060", "K-10062"):
    print(order_id, conn.execute("""
        SELECT o.order_date, o.total_amount FROM stg_orders o
        JOIN stg_payments p ON p.order_id = o.order_id AND p.status = 'captured'
        JOIN stg_customers c ON c.customer_id = o.customer_id
        WHERE o.status <> 'cancelled' AND o.order_id = ?""", (order_id,)).fetchall())
EOF
```

```text
rows: 16
K-10008 [('2026-09-01', 126.37)]
K-10059 [('2026-09-01', 45.9)]
K-10060 [('2026-09-02', 67.25)]
K-10062 []
```

Y R12 con dos carpetas de salida:

```bash
tmp=$(mktemp -d)
uv run python -m kivora --out "$tmp/a"
uv run python -m kivora --out "$tmp/b"
cmp "$tmp/a/daily_sales.csv" "$tmp/b/daily_sales.csv" && echo "identical"
```

## 4. `top_customers`

No tiene contrato, pero comparte staging y joins con `daily_sales`, y por tanto parte de sus defectos:

| Defecto | ¿Lo comparte? | Dónde |
| --- | --- | --- |
| R4, día en UTC | No: no agrupa por día | |
| R5, sin convertir a euros | Sí | `sql/top_customers.sql:8` |
| R6, país vacío | No: no usa el país | |
| R7, varias versiones del pedido | Sí | `sql/staging.sql:6` |
| R8, varias versiones del cliente | No: no une con clientes | |
| R9, varios pagos cobrados | Sí | `sql/top_customers.sql:10` |
| R10, pedidos sin cliente | Al revés: los incluye, incluso con `customer_id` vacío | `sql/top_customers.sql:9-14` |
| R11, moneda desconocida e importe vacío | Sí | `sql/top_customers.sql:8`, `sql/staging.sql:13` |
| R13, formato de los importes | Sí, aunque hoy no afecta a ninguna fila | `sql/top_customers.sql:8`, `kivora/pipeline.py:23` |

Por R10, las dos tablas pueden no cuadrar entre sí: una venta de un cliente inexistente aparece en `top_customers.csv` y no en `daily_sales.csv`.

R5 ya altera el resultado actual. C004 compra en dólares y aparece con 947.72, cuando son 871.88 EUR; sigue siendo el primero. En cambio, C025 (341.25 hoy, 399.27 EUR) debería ir por delante de C016 (364.88 EUR) y hoy va detrás. Las cifras en euros salen del último listado de la consulta de 3.2.

## 5. Qué comprueban los tests

### 5.1 Los cuatro tests y `check`

| Comprobación | Qué comprueba de verdad |
| --- | --- |
| `test_pipeline_generates_daily_sales` (`tests/test_pipeline.py:41`) | Que hay al menos una fila. No mira su contenido |
| `test_sales_dates_are_iso` (`tests/test_pipeline.py:47`) | Que la fecha tiene formato `AAAA-MM-DD`. No mira si el día es correcto |
| `test_exact_duplicate_orders_counted_once` (`tests/test_pipeline.py:53`) | Que un pedido repetido idéntico en el mismo fichero cuenta una vez |
| `test_gross_matches_source_total` (`tests/test_pipeline.py:66`) | Que la suma coincide con la de los pedidos cobrados, **sin convertir monedas** |
| `tasks.py check` (`kivora/check.py:17-30`) | Que existen los dos CSV, que tienen sus columnas y que `gross_amount` no es negativo |

**Por qué `test_gross_matches_source_total` pasa pese a R5:** calcula el valor esperado sumando `total_amount` tal como viene (`tests/test_pipeline.py:73`), es decir, repite el mismo error que el SQL. Los dos lados dan 7840.72. Este test contradice el contrato: **fallará cuando se corrija R5**, y habrá que corregirlo a la vez.

### 5.2 Qué test detectaría cada incumplimiento

La tabla se ha comprobado alterando el SQL en una copia temporal del repositorio y lanzando allí los tests y `check`.

| | Test que lo detectaría | Evidencia |
| --- | --- | --- |
| R1, columnas y grano | Solo en parte: `check` detecta columnas que faltan | Al renombrar `country`, 4 tests pasan y `check` falla. Al quitar el país del `GROUP BY`, todo pasa |
| R2, qué es una venta | Solo en parte: `test_gross_matches_source_total` detecta pagos no cobrados | Al aceptar pagos `failed`, falla. Al aceptar cancelados, todo pasa, porque los datos no tienen ninguno |
| R3, duplicados exactos | `test_exact_duplicate_orders_counted_once` y `test_gross_matches_source_total` | Al quitar `DISTINCT` de `stg_orders`, fallan los dos |
| R4, día en Madrid | Ninguno | Con todas las ventas en `1999-01-01`, todo pasa |
| R5, conversión a euros | Ninguno; `test_gross_matches_source_total` exige lo contrario | Al convertir a euros, ese test falla |
| R6, `UNKNOWN` | Ninguno | Pasan igual con el país vacío y con `UNKNOWN` |
| R7, versiones de pedido | Ninguno | Ni los datos ni los tests incluyen el caso |
| R8, versiones de cliente | Ninguno | Ídem |
| R9, varios pagos cobrados | Ninguno | Ídem |
| R10, pedidos sin cliente | Ninguno | Ídem |
| R11, moneda desconocida e importe vacío | Ninguno | Ídem |
| R12, salida determinista | Ninguno | Con `ORDER BY random()`, todo pasa |
| R13, formato de los importes | Ninguno | Los datos actuales incluyen el caso y todo pasa: los tests y `check` leen el importe con `float()` |

Para repetir una alteración, por ejemplo la de R4:

```bash
tmp=$(mktemp -d)
cp -r kivora sql tests data pyproject.toml "$tmp"
sed -i.bak "s/substr(created_at, 1, 10)/'1999-01-01'/" "$tmp/sql/staging.sql"
uv run python -m pytest -q --rootdir "$tmp" -c "$tmp/pyproject.toml" "$tmp/tests"
```

### 5.3 Qué falta

- Un test por cada defecto, de R4 a R11 y R13, con cifras esperadas calculadas a mano y no con la misma lógica que el SQL.
- Pedidos cancelados, orden y grano de la salida, y dos ejecuciones idénticas.
- Cualquier comprobación del contenido de `top_customers`: con `LIMIT 1` en lugar de `LIMIT 10`, los 4 tests y `check` siguen pasando.

## 6. Se puede confiar en la documentación

| Documento | Valoración |
| --- | --- |
| `CLAUDE.md` heredado | **No.** Sus dos comandos y dos de sus tres notas son falsos |
| `README.md` | Sí para ejecutar el proyecto. "Funciona" solo significa que termina sin errores |
| `docs/sources.md` | Sí, con un matiz sobre los reenvíos |
| `docs/data-contracts/daily_sales.md` | Es la referencia de lo que debe cumplirse, pero no describe lo que ocurre hoy |

Afirmaciones que no se sostienen:

| Documento | Afirmación | Comando que la desmiente | Resultado |
| --- | --- | --- | --- |
| `CLAUDE.md` heredado, línea 7 | Se ejecuta con `python run.py` | `uv run python run.py` | `No such file or directory`, código 2 |
| `CLAUDE.md` heredado, línea 8 | Tests con `unittest discover` | `uv run python -m unittest discover tests` | `Ran 0 tests`, código 5 |
| `CLAUDE.md` heredado, línea 12 | Los importes ya vienen en euros | `grep -hcE ',(GBP\|USD),' data/inbox/*/orders.csv` | 4, 8 y 4 registros en libras o dólares |
| `CLAUDE.md` heredado, línea 13 | Las consultas están en `queries/` | `ls queries` | No existe; están en `sql/` |
| `README.md`, línea 26 | El pipeline funciona con los datos actuales | Consulta de 3.2 | Termina sin errores, pero da 7840.72 en lugar de 7905.15 EUR |
| `README.md`, línea 19 | `top_customers` son los diez que más han comprado | Consulta de 3.2 | Ordena mezclando monedas: C016 va por delante de C025 |
| `docs/sources.md`, líneas 4-5 | Cada carpeta trae registros nuevos o modificados | `grep -n K-10060 data/inbox/*/orders.csv` | El mismo registro, sin cambios, en 2026-09-02 y 2026-09-03 |
| Contrato, líneas 15, 16, 18 y 39-40 | Día de Madrid, `UNKNOWN`, importes en EUR y suma en EUR | Consulta de 3.2 | No se cumple (R4, R5 y R6) |
| Contrato, línea 18 | Dos decimales | `grep PT output/daily_sales.csv` | `201.0` (R13) |
| Contrato, líneas 22, 27 y 34-35 | Última versión, cada venta una sola vez, informar de monedas desconocidas | Script de 3.3 | No se cumple (R7, R8, R9 y R11) |

El `CLAUDE.md` heredado es el del commit `8fa7afd`: `git show 8fa7afd:CLAUDE.md`. Su línea 14, que la salida se escribe en `output/`, es correcta.

El resto de lo que dice `docs/sources.md` sobre formatos se cumple en los datos actuales: marcas de tiempo en UTC con `Z`, punto decimal, y estados y métodos de pago dentro de los valores descritos. El contrato, por su parte, no define qué hacer con un importe vacío ni con un pedido sin cliente.
