# Triage

## 1. Tabla de prioridades

> **Nota:** el nivel de servicio determina la prioridad por defecto (Anexo C, parte 5). Que Elite esté por encima de Critical es un supuesto mío, que confirmaría con el líder técnico.

| Hallazgo | Nivel de servicio | Prioridad | Justificación | Orden de atención |
|---|---|---|---|---|
| Caída de `bot_radicacion_eps` por la memoria. La falla de la base de datos y la lentitud del portal de la EPS van dentro de este hallazgo, como consecuencias. | Elite | P1 | El proceso del bot está totalmente caído. El cliente tiene encima la fecha del cierre del miércoles 21, y esto significa pérdida de tiempo y dinero para ellos. | 1.º |
| `bot_facturacion_electronica`, con 3200 mensajes en la dead-letter por el NIT. | Critical | P1 | Es Critical, pero está fallando, y lo peor es que probablemente el cliente aún no lo sabe. La dead-letter acumula 3200 mensajes desde hace 4 días, y seguirá haciéndolo. Es un error que tiene que atenderse pronto, aunque el bot no falle por completo. | 2.º |
| El log de `bot_radicacion_eps` expone datos de pacientes. | Elite | P1 | Aunque no es un bloqueante dentro del bot de radicación, es muy importante arreglarlo, porque compromete la seguridad de los datos de los pacientes y tiene riesgo de incumplimiento legal. Va antes que autorizaciones porque el log sigue guardando esos datos en cada corrida, y mi parte es rápida: sacar el ticket y pasarlo a protección de datos. | 3.º |
| `bot_autorizaciones`, con la duración subiendo. | Elite | P2 | Aunque es Elite, lo pongo en P2 porque sigue funcionando: no es un bloqueante ni le hace perder dinero al cliente. Presenta un aumento significativo en la duración de sus ejecuciones. Lo dejo en revisión: si sube de la misma forma el 20, lo paso a P1. | 4.º |
| `bot_informes_internos`. | Standard | P3 | Este bot no le está haciendo perder dinero a ningún cliente. Pero si este informe alimenta la labor de diagnóstico, lo subiría a P2. | 5.º |
| `bot_radicacion_eps` arranca 10 minutos antes de lo programado. | Elite | P3 | No es un bloqueante, ni le hace perder tiempo al cliente. | 6.º |
| El tablero no dice en qué zona horaria está. | — | P3 | No es urgente y puede solucionarse con una aclaración de la Dirección de Operaciones de Producto. | 7.º |

## 2. Plan de las primeras 2 horas

Las horas son de Colombia. El turno empieza el lunes 19 de octubre a las 7:30 a.m.

### Qué reviso y en qué orden

| Hora | Qué hago |
|---|---|
| 7:30 | Reviso los correos de los clientes, empezando por el de la coordinadora de facturación. |
| 7:30 a 7:50 | Reviso el tablero de ejecuciones, los logs y el estado de las colas. |
| 7:50 a 8:00 | Escalo a la Dirección de Operaciones de Producto lo que se describe abajo. |
| 7:50 a 8:00 | Abro el ticket y le hago las preguntas al RPA developer. |
| 7:50 a 8:00 | Le hago mis dos preguntas al líder técnico. |
| 8:00 | Le respondo a la coordinadora de facturación (mensaje 3b de `CLIENTE.md`). |
| 8:00 a 9:30 | Doy seguimiento a mis mensajes. Luego reviso constantemente el estado de los bots, en especial si siguen acumulando mensajes en sus colas dead-letter, y estoy pendiente de sus logs y del tablero. |
| 8:30 | Le escribo al cliente de facturación electrónica (ver abajo). |
| 9:30 | Le actualizo a la coordinadora de facturación los hallazgos y las respuestas que haya dado el equipo. |

### Cuándo escalo y a quién

Escalo a las 7:50, con los hallazgos de la revisión.

**Dirección de Operaciones de Producto**
- **Memoria del servidor del bot de radicación:** les pido que la aumenten antes de las 9:00, porque el cierre del cliente es el miércoles 21 y el bot necesita tiempo para sacar las facturas pendientes: las 1030 que muestra el estado de colas y las que hayan llegado hasta ese momento. No arregla el problema, pero lo contiene y da esa ventana. Subir la memoria es lo que permite volver a correr el bot: apenas me confirmen que ya la subieron, lo coordino con ellos para correrlo ese mismo día, y yo estoy pendiente de la memoria mientras corre.
- **Logs de `bot_radicacion_eps` del 13 al 16 de octubre:** para que el RPA developer revise el tamaño de los lotes y vea si la falla se debe a eso.
- **Base de datos `rpa-prod-db`:** les pregunto si la comparten otros bots.
- **Logs de `bot_autorizaciones` del 16, 17, 18 y 19 de octubre:** incluyo el 16 para ver cómo se ve un procesamiento normal del bot. También busco si la lentitud del portal de la EPS se presentó en este bot.
- **Logs de `bot_informes_internos` del 14 al 19 de octubre:** para encontrar más pistas del error de plantilla no encontrada y completar el ticket o armar una mejor hipótesis. Incluyo el 14 para saber si tiene el mismo patrón que los demás días.

**RPA developer**
- **Ticket por la memoria de `bot_radicacion_eps`:** que revise y corrija la causa de la acumulación de memoria. Le entrego mis hallazgos. Mientras llega esa corrección, el bot vuelve a correr con la memoria aumentada, como se describe arriba.
- **Tamaño de los lotes:** que revise los logs de `bot_radicacion_eps` del 13 al 16 de octubre que me da la Dirección de Operaciones de Producto.
- **Datos de pacientes en el log:** le pido que el bot deje de escribir en el log el documento, el nombre y el diagnóstico de los pacientes de aquí en adelante. Los logs viejos que ya los tienen los escalo a quien vea la protección de datos en DSI. Como no sé quién es, se lo pregunto al líder técnico.
- **NIT de `bot_facturacion_electronica`:** le pregunto si hizo algún cambio en el bot el 15 de octubre, para saber si el error del NIT inválido viene de algo interno o del cliente.
- **Duración de `bot_autorizaciones`:** le pregunto si hizo algún cambio en el bot el 17 de octubre que haga que la duración promedio de sus ejecuciones esté aumentando.
- **Plantilla de `bot_informes_internos`:** que revise el error de la plantilla 'resumen_v2' no encontrada.

**Líder técnico**
- **Protección de datos:** le pregunto quién ve la protección de datos en DSI, para escalarle los logs viejos que ya tienen datos de pacientes.
- **Contacto del cliente de facturación electrónica:** se lo pido antes de escribirle al cliente a las 8:30.

**Cliente de facturación electrónica**
- Antes de escribirle, le pido el contacto al líder técnico. A las 8:30 le escribo un correo para avisarle que hay 3200 facturas retenidas porque el NIT del prestador no coincide con el registrado ante la EPS, y que ya lo estamos revisando para saber de dónde viene. Le digo que el resto de sus facturas sigue saliendo normal y que le escribo a las 12:00 con avances.

## 3. Qué no voy a hacer, y por qué

- **No voy a arreglar los bots por mi cuenta ni a aumentar la memoria del servidor.** Eso les corresponde al RPA developer y a la Dirección de Operaciones de Producto.
- **No le voy a dar al cliente falsas promesas ni soluciones sin confirmar.** Por ejemplo, no le diría al cliente de facturación electrónica que el bot falla porque él está enviando mal el NIT: todavía no sabemos si el NIT viene de él o de algo interno de DSI. Lo que le diga, se lo diré con claridad y en un lenguaje que pueda entender.
- **No me voy a quedar con dudas.** Lo más importante para mí es preguntar cuando algo no me queda claro y pedir ayuda. Si no sé cómo responderle algo al cliente, primero se lo pregunto al equipo.

## 4. La llamada que nadie contesta

**Qué haría:**
- Seguiría intentando comunicarme con el equipo cada 15 minutos, por distintos canales.
- Si nadie responde, escalaría a quien esté por encima del líder técnico. Como no sé quién es, lo averiguaría desde el primer día del turno.
- Mientras tanto, adelantaría otros incidentes, dentro de los límites de mi rol.
- Le dejaría un mensaje al cliente contándole la situación con claridad, antes de que él llame, para que se entere por mí y sepa que estamos atendiendo el incidente.

**Qué no haría bajo ninguna circunstancia:**
- Arreglar el bot por mi cuenta ni tocar la infraestructura, porque no me compete.
- Volver a correr el bot si no cambió nada, ni la memoria ni el bot, porque volvería a fallar igual.

**Qué dejaría registrado:**
- Todos los hallazgos e incidentes, con fechas, horas, pruebas y preguntas abiertas, para que el equipo pueda resolverlos lo más pronto posible.
- Lo que hablé con el cliente y lo que sabe del problema, para que el equipo también lo tenga en cuenta.
- Cada intento de contacto: a quién llamé, a qué hora y por qué canal.
