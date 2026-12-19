# daily-sales Specification

## Purpose

Describe cómo se calculan hoy las ventas por día y país de `daily_sales.csv`, que alimentan el cuadro de mando de Dirección Comercial. Recoge el comportamiento actual, no el deseado: lo que incumple `docs/data-contracts/daily_sales.md` aparece como "Defecto conocido".

## Requirements

### Requirement: R1 Fichero y grano
El pipeline SHALL generar `daily_sales.csv` con las columnas `sales_date`, `country`, `orders_count` y `gross_amount`, con una fila por cada combinación de día y país, ordenadas por día y país.

#### Scenario: Salida de los tres primeros días
- **WHEN** se ejecuta el pipeline sobre los días 2026-09-01, 2026-09-02 y 2026-09-03 de `data/inbox/`
- **THEN** `daily_sales.csv` tiene 16 filas que suman 67 ventas y 7840.72 en `gross_amount`

### Requirement: R2 Pedidos que cuentan como venta
El pipeline SHALL contar como venta los pedidos cuyo `status` no es `cancelled` y que tienen al menos un pago con `status = captured`.

#### Scenario: Pedido sin ningún pago cobrado
- **WHEN** se procesa el pedido K-10062 del cliente C024, de 99.00 EUR (`data/inbox/2026-09-02/orders.csv`), cuyos pagos P-30066 y P-30067 están en `failed` (`data/inbox/2026-09-02/payments.csv`)
- **THEN** el pedido no se cuenta en `daily_sales.csv`

#### Scenario: Pago fallido seguido de uno cobrado
- **WHEN** se procesa el pedido K-10008, de 126.37, con el pago P-30008 en `failed` y el pago P-30009 en `captured` (`data/inbox/2026-09-01/payments.csv`)
- **THEN** el pedido se cuenta una sola vez, con importe 126.37

#### Scenario: Pedido cancelado (ejemplo sintético)
- **WHEN** la única versión de un pedido tiene `status = cancelled` y un pago `captured`
- **THEN** el pedido no se cuenta

### Requirement: R3 Duplicados exactos de pedidos
El pipeline SHALL contar una sola vez un pedido recibido varias veces con todos sus campos idénticos, aunque llegue en carpetas de días distintos.

#### Scenario: Duplicado en el mismo fichero
- **WHEN** el pedido K-10059, de 45.90 EUR, aparece dos veces en `data/inbox/2026-09-01/orders.csv`
- **THEN** se cuenta una sola vez, con importe 45.90

#### Scenario: Duplicado en días distintos
- **WHEN** el pedido K-10060, de 67.25 GBP, aparece en `data/inbox/2026-09-02/orders.csv` y en `data/inbox/2026-09-03/orders.csv`
- **THEN** se cuenta una sola vez, en el día 2026-09-02

### Requirement: R4 Día de la venta en UTC
El pipeline SHALL asignar cada venta al día UTC de `created_at`.

**Defecto conocido (visible):** incumple la definición de `sales_date` del contrato, que exige el día en `Europe/Madrid`. Causa: `sql/staging.sql:14`.

#### Scenario: Venta después de medianoche en Madrid
- **WHEN** se procesa el pedido K-10053 del cliente C003 (ES), de 107.92 EUR, creado el `2026-09-01T22:10:55Z` (`data/inbox/2026-09-01/orders.csv`)
- **THEN** la venta se asigna a 2026-09-01, aunque en Madrid ya era 2026-09-02

#### Scenario: Día que no aparece en la salida
- **WHEN** se procesa el pedido K-10056 del cliente C008 (GB), de 91.34 GBP, creado el `2026-09-03T23:05:49Z` (`data/inbox/2026-09-03/orders.csv`)
- **THEN** la venta se asigna a 2026-09-03 y la salida no tiene ninguna fila de 2026-09-04

### Requirement: R5 Importes sin convertir a euros
El pipeline SHALL sumar `total_amount` en la moneda original de cada pedido, redondeando la suma a dos decimales, sin aplicar los tipos de cambio.

**Defecto conocido (visible):** incumple el apartado "Importes" del contrato, que exige EUR. Causa: `sql/daily_sales.sql:10`. La tabla de tipos se carga, pero ningún SQL la usa.

#### Scenario: Ventas en libras sumadas como euros
- **WHEN** se procesan los pedidos K-10002 (163.17 GBP), K-10014 (74.08 GBP) y K-10057 (88.00 GBP) de `data/inbox/2026-09-01/orders.csv`
- **THEN** la fila de 2026-09-01 y GB tiene 3 ventas y `gross_amount` 325.25, en lugar de 380.54 EUR

### Requirement: R6 País vacío
El pipeline SHALL agrupar las ventas de clientes sin país en una fila con `country` vacío.

**Defecto conocido (visible):** incumple la definición de `country` del contrato, que exige `UNKNOWN`. Causa: `sql/staging.sql:22` y `sql/daily_sales.sql:8`.

#### Scenario: Clientes sin país informado
- **WHEN** se procesan los pedidos K-10005 (cliente C019, 68.29 EUR), K-10009 (C007, 166.04 EUR) y K-10066 (C007, 80.62 EUR) de `data/inbox/2026-09-01/orders.csv`, y ambos clientes tienen `country` vacío en `data/inbox/2026-09-01/customers.csv`
- **THEN** hay una fila de 2026-09-01 con `country` vacío, 3 ventas y `gross_amount` 314.95

### Requirement: R7 Varias versiones de un pedido
El pipeline SHALL tratar como pedidos independientes las versiones de un mismo `order_id` que difieren en algún campo.

**Defecto conocido (latente):** incumple "Qué es una venta" del contrato, que solo considera la última versión. Causa: `sql/staging.sql:6`.

#### Scenario: Importe modificado (ejemplo sintético)
- **WHEN** un pedido cobrado se recibe con 10.00 EUR y después, con `updated_at` posterior, con 12.00 EUR
- **THEN** se cuentan 2 ventas y `gross_amount` 22.00, en lugar de 1 venta y 12.00

#### Scenario: Pedido cancelado más tarde (ejemplo sintético)
- **WHEN** un pedido cobrado de 10.00 EUR se vuelve a recibir con `status = cancelled` y `updated_at` posterior
- **THEN** se sigue contando 1 venta de 10.00, en lugar de ninguna

### Requirement: R8 Varias versiones de un cliente
El pipeline SHALL contar cada venta una vez por cada versión distinta de su cliente.

**Defecto conocido (latente):** incumple la garantía de que cada venta cuenta una sola vez. Causa: `sql/staging.sql:19` y el join de `sql/daily_sales.sql:15`.

#### Scenario: Cliente que cambia de país (ejemplo sintético)
- **WHEN** un cliente con una venta de 10.00 EUR se recibe primero con país ES y después con país FR
- **THEN** la venta aparece en dos filas, una de ES y otra de FR, con 10.00 cada una

### Requirement: R9 Varios pagos cobrados
El pipeline SHALL contar cada venta una vez por cada registro de pago con `status = captured`, incluidos los registros de pago repetidos.

**Defecto conocido (latente):** incumple "cada venta cuenta una sola vez, tenga los pagos que tenga". Causa: el join de `sql/daily_sales.sql:12`; `sql/staging.sql:28` no elimina pagos duplicados.

#### Scenario: Dos pagos cobrados (ejemplo sintético)
- **WHEN** un pedido de 10.00 EUR tiene dos pagos `captured` con distinto `payment_id`
- **THEN** se cuentan 2 ventas y `gross_amount` 20.00, en lugar de 1 venta y 10.00

#### Scenario: El mismo pago recibido dos veces (ejemplo sintético)
- **WHEN** el registro del pago `captured` de un pedido de 10.00 EUR se recibe dos veces idéntico
- **THEN** se cuentan 2 ventas y `gross_amount` 20.00, en lugar de 1 venta y 10.00

### Requirement: R10 Pedidos sin cliente
El pipeline SHALL omitir de `daily_sales.csv`, sin informar de ello, los pedidos cuyo `customer_id` está vacío o no existe entre los clientes recibidos.

**Defecto conocido (latente):** la suma de `gross_amount` deja de coincidir con la suma de las ventas, que el contrato garantiza. Causa: el join de `sql/daily_sales.sql:15`.

#### Scenario: Cliente inexistente (ejemplo sintético)
- **WHEN** un pedido cobrado de 10.00 EUR pertenece a un cliente que no figura en ningún `customers.csv`
- **THEN** `daily_sales.csv` no contiene la venta y la ejecución termina sin ningún aviso

### Requirement: R11 Moneda desconocida e importe vacío
El pipeline SHALL contar los pedidos cuya moneda no está en la tabla de tipos de cambio con su importe original, y los pedidos con `total_amount` vacío con importe 0, sin informar de ninguno de ellos.

**Defecto conocido (latente):** el contrato exige no usar los registros en monedas desconocidas e informar de ellos; no define el importe vacío. Causa: `sql/daily_sales.sql:10` y `sql/staging.sql:13`.

#### Scenario: Moneda fuera de la tabla (ejemplo sintético)
- **WHEN** un pedido cobrado de 10.00 CHF se procesa con una tabla de tipos de cambio sin CHF
- **THEN** se cuenta 1 venta con `gross_amount` 10.0 y sin ningún aviso

#### Scenario: Importe vacío (ejemplo sintético)
- **WHEN** un pedido cobrado se recibe con `total_amount` vacío
- **THEN** se cuenta 1 venta con `gross_amount` 0.0 y sin ningún aviso

### Requirement: R12 Salida determinista
El pipeline SHALL generar un `daily_sales.csv` idéntico en dos ejecuciones sobre los mismos datos.

#### Scenario: Dos ejecuciones seguidas
- **WHEN** se ejecuta el pipeline dos veces sobre los días 2026-09-01 a 2026-09-03 de `data/inbox/`, con dos carpetas de salida distintas
- **THEN** los dos ficheros `daily_sales.csv` son idénticos byte a byte

### Requirement: R13 Formato de los importes
El pipeline SHALL escribir `gross_amount` redondeado a dos decimales como máximo, sin completar con ceros los decimales que faltan.

**Defecto conocido (visible):** incumple la definición de `gross_amount` del contrato, que exige dos decimales. Solo afecta al formato, no al valor. Causa: `sql/daily_sales.sql:10` redondea el número y `kivora/pipeline.py:23` lo exporta sin darle formato.

#### Scenario: Importe acabado en cero
- **WHEN** se procesa el pedido K-10013 del cliente C030 (PT), de 201.00 EUR (`data/inbox/2026-09-01/orders.csv`)
- **THEN** la fila de 2026-09-01 y PT muestra `gross_amount` como `201.0`, en lugar de `201.00`
