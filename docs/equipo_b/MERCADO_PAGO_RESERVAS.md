# Pagar una reserva con Mercado Pago (equipo B, 21 de diciembre)

## Qué había antes

El proyecto del equipo A ya conectaba Mercado Pago, pero **solo para que las pymes paguen su plan** (`pagos/`).
Para las reservas, la base v11 tenía todo pensado (regla 19, `reservas.medio_pago_reserva = mercado_pago`,
`estado_pago_mercado_pago`, `cargo_procesamiento_pesos`, `emprendedores.pago_tarjeta_autorizado`), pero nada lo usaba:
las reservas solo se pagaban por transferencia.

## Qué se agregó

El viajero elige en el paso 3 cómo pagar: **transferencia** (como antes) o **Mercado Pago (tarjeta)**.

- Mercado Pago aparece solo si la administradora marcó **"Pago con tarjeta autorizado"** en la pyme
  (Panel › Pymes › Postulaciones › la pyme › Datos comerciales). Transferencia aparece si la pyme tiene su cuenta bancaria.
- Con tarjeta se suma el **cargo de procesamiento** (2 % al partir). La administradora lo cambia en
  Panel › Pymes › **Reservas y publicidad**. El IVA se calcula sobre el servicio, no sobre el cargo.
- El viajero tiene el mismo plazo para pagar (24 horas). Si no paga, la reserva expira y libera las fechas.
- **Pagada con Mercado Pago, la reserva queda aceptada al tiro** y llega el voucher: el pago ya lo verificó Mercado Pago
  y las fechas ya estaban apartadas, así que la pyme no revisa un comprobante. A la pyme le llega el aviso.
- Si se rechaza el pago, puede intentar de nuevo mientras no venza el plazo.
- Si después se cancela con devolución, la devolución **se registra sola** como reembolso a la tarjeta.
  En esta versión es simulado (ver "Lo que falta para cobrar de verdad").
- Nunca se acredita por volver de la página de pago: solo cuando Mercado Pago confirma la orden con el mismo id,
  referencia (el código de la reserva), CLP, monto y estado `processed`/`accredited` (regla 37). Un reintento reutiliza la orden.

Usa la misma conexión del equipo A (`pagos/mercado_pago.py`, sin cambios) y el mismo `MP_MODE` del `.env`.

## Cómo probarlo

### Modo demo (`MP_MODE=demo`, el que viene por defecto)

No necesita cuentas ni internet. "Pagar con Mercado Pago" abre una página de BioTour con
**"Simular pago aprobado"** y **"Simular pago rechazado"**. No se mueve dinero. Es el modo para la presentación.
Los pasos están en `GUIA_EJECUCION.md`, bloque 4b (con Camila y la Cabaña Los Robles de Pilar).

### Ambiente de prueba de Mercado Pago (`MP_MODE=test`)

Abre el Checkout de Mercado Pago de verdad, pero en el ambiente de prueba (solo órdenes `ORDTST`, sin dinero real).

1. En el `.env`: `MP_MODE=test`, `MP_ACCESS_TOKEN` (token de prueba) y `MP_TEST_USER_ID` (User ID del vendedor de prueba).
   Son las mismas credenciales de prueba que se usan para los planes. **Nunca subirlas a GitHub.**
2. Reiniciar el servidor, reservar en la Cabaña Los Robles, elegir Mercado Pago y presionar "Pagar con Mercado Pago".
3. Pagar con una tarjeta de prueba de Mercado Pago Chile, por ejemplo Mastercard `5416 7526 0258 2580`, CVV `123`,
   vencimiento `11/30`. El **nombre del titular** decide el resultado: `APRO` = aprobado, `OTHE` = rechazado,
   `CONT` = pendiente. Documento: otro, `123456789`.
4. Volver a BioTour y presionar **"Ya pagué, revisar el pago"**. Si se cerró todo, `python manage.py conciliar_pagos`.
5. Si tienen una dirección pública (`PUBLIC_BASE_URL`, https), Mercado Pago devuelve solo a la reserva y el aviso
   automático (webhook `/mi-plan/aviso-mercado-pago/`) también confirma las reservas.

## Lo que falta para cobrar de verdad (fase 2)

- Que la plata llegue a la **cuenta de Mercado Pago de cada pyme** (tabla `integraciones_mercado_pago`, con OAuth).
  Hoy la orden de prueba se crea con la cuenta de prueba de BioTour.
- Hacer el **reembolso por la API** de Mercado Pago al cancelar. Hoy se registra como hecho.

## Archivos

- Nuestros: `reservas/pago_mercado_pago.py` (nuevo), `reservas/models.py` (`OrdenPagoReserva`, tabla `ordenes_pago_reserva`,
  migración `reservas/0004_pago_mercado_pago`), `reservas/servicios.py`, `reservas/views.py`, `reservas/urls.py`,
  `reservas/templates/reservas/paso_3.html`, `detalle.html`, `pago_simulado.html` (nuevo), `panel/views_reservas.py`
  (campo del cargo), `fichas/management/commands/cargar_demo.py` (Pilar acepta tarjeta), `static/css/ajustes.css`.
- **Del equipo A (para avisarles):** `pagos/views.py` (el aviso de Mercado Pago también busca órdenes de reservas) y
  `pagos/management/commands/conciliar_pagos.py` (también revisa reservas). Su conexión `pagos/mercado_pago.py` no se tocó.
