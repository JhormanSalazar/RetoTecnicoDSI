# Diagnóstico

## 1. ¿Qué pasó?

### Línea de tiempo general

El tablero solo trae la fecha de cada ejecución, sin hora, y se asume que está en UTC (ver sección 5). El corte del estado de colas es el 19 de octubre a las 12:20 UTC, las 07:20 en Colombia.

| UTC | Colombia | Incidente | Qué pasó | Fuente |
|---|---|---|---|---|
| 14 oct 11:20 | 14 oct 06:20 | Bot de informes internos | Mensaje más antiguo de su cola dead-letter, 5 días y 1 hora antes del corte. | Anexo C: estado de colas |
| 14 oct (sin hora) | — | Bot de informes internos | Falla por primera vez, con tasa de éxito en 0%. El 15 funciona, y desde el 16 falla todos los días. | Anexo B: tablero y Anexo C: muestra de dead-letter |
| 15 oct 10:04 | 15 oct 05:04 | Bot de facturación electrónica | Primer mensaje de su cola dead-letter. Desde ese día falla una ejecución por día, con tasa de éxito en 92%, hasta el 19. | Anexo B: tablero y Anexo C |
| 17 oct 01:50:02 | 16 oct 20:50:02 | Bot de radicación | Arranca la ejecución 8841 con un lote de 1842 facturas. | Anexo A: log |
| 17 oct 02:31:14 | 16 oct 21:31:14 | Bot de radicación | El servidor se queda sin memoria y el sistema mata el proceso del bot. | Anexo A: log |
| 17 oct 03:02:50 | 16 oct 22:02:50 | Bot de radicación | Tras 31 minutos sin poder conectarse a la base de datos, termina en FAILED con 812 de 1842 facturas radicadas. | Anexo A: log |
| 17 oct (sin hora) | — | Bot de autorizaciones | Su duración sube a 38 minutos; el promedio de sus tres primeros días era 22. | Anexo B: tablero |
| 18 y 19 oct (sin hora) | — | Bot de radicación | Vuelve a fallar con el mismo patrón y tasa de éxito en 0%. | Nota del Anexo A y Anexo B |
| 19 oct (sin hora) | — | Bot de autorizaciones | Su duración llega a 44 minutos, el doble de lo habitual. | Anexo B: tablero |
| 19 oct 12:15 | 19 oct 07:15 | Bot de radicación | La coordinadora de facturación del cliente del bot de radicación escribe "URGENTE - cuentas sin radicar". Su equipo no ve radicadas en el portal de la EPS las cuentas de la semana pasada: tres días sin movimiento. Tienen cierre de facturación el miércoles 21 y, si no se radican a tiempo, la cartera se les corre un mes. Pide saber qué pasó y cuándo queda resuelto. | Anexo C: correo del cliente |
| 19 oct 12:20 | 19 oct 07:20 | Bot de facturación electrónica | Su cola dead-letter tiene 3200 mensajes, con el error `BUSINESS_RULE_INVALID_NIT`. | Anexo C: estado de colas y muestra de dead-letter |
| 19 oct 12:20 | 19 oct 07:20 | — | Corte del estado de colas. | Anexo C |

### Detalle: bot de radicación

El bot de radicación (`bot_radicacion_eps`, ejecución 8841) se cayó porque el servidor `ec2-prod-rpa-03` se quedó sin memoria. No logró recuperarse y radicó 812 de 1842 facturas, así que quedaron 1030 sin radicar en esa ejecución.

El log está en UTC. Colombia es UTC-5, por eso la ejecución del 17 de octubre en UTC ocurrió la noche del **16 de octubre** en Colombia.

| UTC (17 oct) | Colombia (16 oct) | Qué pasó |
|---|---|---|
| 01:50:02 | 20:50:02 | Se dispara la ejecución programada. |
| 01:50:03 | 20:50:03 | El bot se conecta al broker y se suscribe a la cola `q.radicacion.eps`. |
| 01:50:11 | 20:50:11 | Recibe un lote de 1842 facturas pendientes. |
| 02:11:03 | 21:11:03 | Lleva 700 facturas radicadas. |
| 02:14:08 | 21:14:08 | Primera señal de alarma: la memoria del servidor llega al 91% (14.6 de 16 GB). |
| 02:22:40 | 21:22:40 | La memoria sube al 96% (15.4 de 16 GB). |
| 02:24:17 | 21:24:17 | El bot reporta que el portal de la EPS responde lento: 8.4 segundos, cuando lo habitual es 1.2. |
| 02:31:14 | 21:31:14 | El servidor se queda sin memoria y el sistema mata el proceso del bot. Última factura confirmada: FE-89013. |
| 02:31:15 | 21:31:15 | El supervisor detecta la caída y reinicia el worker (intento 1 de 5). |
| 02:31:22 | 21:31:22 | Primer fallo de conexión con la base de datos `rpa-prod-db`. |
| 02:31:22 a 03:02:49 | 21:31:22 a 22:02:49 | Durante 31 minutos el worker no logra conectarse a la base de datos, aun con los reinicios. |
| 03:02:49 | 22:02:49 | Se alcanza el máximo de reintentos y el supervisor detiene el bot con 812 de 1842 facturas radicadas. |
| 03:02:50 | 22:02:50 | La ejecución termina en estado FAILED. |

**18 y 19 de octubre:** según la nota del Anexo A, el log de esos días contiene el mismo patrón y el bot no volvió a completar una ejecución. Me apoyo en esa nota para darlo por confirmado, sin pedir esos logs.

**Por confirmar: la lentitud del portal de la EPS.** Aparece 2 minutos después de que la memoria llega al 96%, así que parece una consecuencia de la sobrecarga del servidor. Pero el log de un solo bot no basta para descartar que el portal estuviera lento para todos. Le pediría a la Dirección de Operaciones de Producto los logs de los demás bots a esa misma hora, empezando por `bot_autorizaciones` (ver sección 4), para ver si también registraron el aviso.

## 2. Causa raíz

**El proceso del bot fue consumiendo casi toda la memoria del servidor `ec2-prod-rpa-03` mientras procesaba el lote, hasta que el sistema operativo lo mató (out of memory).** La memoria subió de 91% a 96% y a 99% en los 17 minutos previos a la caída. Al morir, el bot usaba 14.8 de 16 GB, el 92% del total.

El log no dice por qué creció el consumo. Lo más probable es un error de desarrollo que hace que el bot acumule memoria y se vuelva lento. Abriría un ticket al RPA developer para que revise y corrija lo que lo esté causando.

**Posible factor: el tamaño del lote.** El bot recibió un lote de 1842 facturas. Si en los días anteriores, cuando no falló, recibió lotes más pequeños, el tamaño del lote podría ser parte de la causa raíz. Le pediría a la Dirección de Operaciones de Producto los logs del bot del 13 al 16 de octubre, para que el RPA developer revise el tamaño de los lotes de esos días.

## 3. Qué es el mismo incidente y qué es independiente

**Mismo incidente: la base de datos `rpa-prod-db` deja de responder como consecuencia de la caída del bot.** Los errores de conexión solo aparecen después de la caída: el primero, 8 segundos más tarde. Su efecto fue impedir que el bot se recuperara, hasta agotar los 5 intentos. Cómo lo comprobé y qué falta confirmar está en la sección 5.

**Independiente: el bot de informes internos falla desde el 14 de octubre.** Empezó a fallar el 14 de octubre, antes de la caída de radicación (noche del 16 en Colombia), así que no tiene relación con esa caída. En la muestra de su cola dead-letter aparece el error `TEMPLATE_RENDER_ERROR` con el detalle "Plantilla 'resumen_v2' no encontrada". Abriría un ticket al RPA developer para que revise ese error. Cómo lo comprobé está en la sección 5.

**Independiente: el bot de facturación electrónica rechaza facturas porque el NIT del prestador no coincide con el registrado ante la EPS.** Su cola dead-letter acumula 3200 mensajes, y en todos se repite el mismo patrón: el error `BUSINESS_RULE_INVALID_NIT` con el detalle "NIT del prestador no coincide con el registrado ante la EPS". Es otro cliente y otro tipo de error: una regla de negocio, no una falla del servidor. Además empezó el 15 de octubre, dos días antes que la caída del bot de radicación. Queda como pregunta abierta para el RPA developer, en un ticket: no se sabe si el NIT viene del cliente o de algo interno de DSI, ni si cambió algo en el bot que lo haya hecho empezar a fallar desde el 15.

## 4. Qué parece un problema y no lo es, y qué no lo parece y sí lo es

**Parece un problema y no lo es:**
- **`bot_kardex_medicamentos` aparece con tasa de éxito en 0% el 17 y el 18 de octubre.** Esos dos días son sábado y domingo, y el bot está programado de lunes a viernes a las 05:00. No se esperaba ninguna ejecución, así que no falló.

**No lo parece y sí lo es:**
- **El log expone datos de pacientes.** Dos líneas DEBUG muestran el documento, el nombre y el diagnóstico sin enmascarar. Pasan desapercibidas porque esas facturas se radicaron bien. El log debería enmascarar esos datos.
- **El bot arranca antes de lo programado.** El tablero lo programa a las 02:00 y el log del 17 de octubre lo muestra arrancando a las 01:50:02 UTC, 10 minutos antes. No hay evidencia de que haya causado esta caída, pero puede traer problemas más adelante, por ejemplo si coincide con otro proceso. Le preguntaría a la Dirección de Operaciones de Producto si el adelanto es intencional.
- **El tablero no dice en qué zona horaria está.** El log sí lo indica. Sin ese dato, la misma ejecución se puede leer con 5 horas de diferencia e incluso en otro día. El tablero debería mostrar la zona de forma explícita.
- **`bot_autorizaciones` tarda el doble, pero nunca falla.** Su duración promedio pasó de 22 minutos en sus primeros tres días a 38 el 17 de octubre y a 44 el 19. Su tasa de éxito se mantiene en 100%, así que quien mire solo las fallas no lo nota. Para saber si se debe a la lentitud del portal de la EPS o a un cambio en el bot, pediría:
  - **A la Dirección de Operaciones de Producto:** los logs del bot, para ver si registra el mismo aviso de lentitud del portal.
  - **Al RPA developer:** si hizo algún cambio en el bot que haya entrado en vigencia el 17 de octubre.
- **`bot_facturacion_electronica` parece fallar poco, pero rechaza muchas facturas.** El tablero solo muestra una ejecución fallida por día desde el 15 de octubre, con una tasa de éxito de 92%. Eso esconde que su cola dead-letter tiene 3200 mensajes, todos con el error de NIT. La tasa de éxito mide ejecuciones, no facturas.

## 5. Cómo lo comprobé

**Causa raíz: ¿la memoria la agotó el bot u otros bots en paralelo?**
- **Hipótesis:** había más bots de los debidos corriendo al mismo tiempo y entre todos sobrecargaron el servidor.
- **Prueba:** revisé en el log cómo evolucionó la memoria y cuánta usaba el proceso que mató el sistema. Además, con una versión de `resumen_turno.py` (commit `6ec1d95`) crucé el horario y la duración de cada bot del tablero con los del bot de radicación, día por día. Al descartar la hipótesis, quité ese cruce del script.
- **Resultado:** la descarté. La memoria fue creciendo de forma progresiva durante la ejecución (91%, 96%, 99%), y al caer el propio bot usaba el 92%. Además, ningún bot con hora fija coincidió con el de radicación, ni en los días buenos ni en los que falló.
- **Límite:** `bot_autorizaciones` (cada 4 horas) y `bot_facturacion_electronica` (cada 2 horas) no se pudieron ubicar, porque el tablero no da su hora exacta. Tampoco dice en qué servidor corre cada bot.

**Base de datos: ¿falla por su cuenta o por la caída del bot?**
- **Hipótesis:** deja de responder como consecuencia de la caída del bot.
- **Prueba:** revisé en el log en qué momento aparecen los errores de conexión con `rpa-prod-db`.
- **Resultado:** no hay ninguno antes de la caída del bot (02:31:14). El primero aparece 8 segundos después y se repiten hasta que el bot se detiene. Según la nota del Anexo A, el mismo patrón se repite el 18 y el 19.
- **Falta:** preguntarle a la Dirección de Operaciones de Producto si otros bots usan la misma base, como `bot_autorizaciones`, que no falló esos días. Si la usan y funcionaron, la base estaba disponible para ellos y se descarta por completo una falla independiente.

**Bot de informes internos: ¿cuándo empezó a fallar y por qué?**
- **Hipótesis:** el bot empezó a fallar el 14 de octubre.
- **Prueba:** crucé el tablero con el estado de colas y la muestra de su cola dead-letter.
  - **Tablero:** tasa de éxito en 0% el 14, 16, 17, 18 y 19 de octubre.
  - **Estado de colas:** el mensaje más antiguo de su cola dead-letter es de 5 días y 1 hora antes del corte (19 de octubre, 12:20 UTC), es decir, del 14 de octubre a las 11:20 UTC.
  - **Muestra de la dead-letter:** cada job fallido lleva la fecha en el nombre (`INF-DIARIO-1014`, `INF-DIARIO-1016`, `INF-DIARIO-1017`), todos con el error `TEMPLATE_RENDER_ERROR` y el detalle "Plantilla 'resumen_v2' no encontrada". No hay job del 15.
- **Resultado:** las tres fuentes coinciden. Falló el 14, funcionó el 15 y desde el 16 falla todos los días: es intermitente al principio y después constante. Su cola dead-letter tiene 18 mensajes, pero el tablero muestra solo 5 días fallidos.
- **Falta:** no puedo saber qué hizo que se cayera sin preguntar. Le preguntaría al RPA developer si los 18 mensajes se deben a que el proceso tiene reintentos, y le pediría a la Dirección de Operaciones de Producto el log del bot.

**Zona horaria: ¿en qué hora está el tablero?**
- **Hipótesis:** está en UTC, como es habitual en los servidores.
- **Prueba:** busqué en el tablero la ejecución del log, que empezó el 17 de octubre a las 01:50 UTC (16 de octubre en Colombia) y duró 72.8 minutos.
- **Resultado:** coincide con UTC. El tablero la registra el 17 de octubre, fallida y con 73 minutos. El 16 de octubre aparece exitosa y con 70 minutos. Es un indicio fuerte, pero lo confirmaría con la Dirección de Operaciones de Producto.
