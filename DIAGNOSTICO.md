# Diagnóstico

## 1. ¿Qué pasó?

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

**18 y 19 de octubre:** según la nota del Anexo A, el log de esos días contiene el mismo patrón y el bot no volvió a completar una ejecución. Le pediría esos logs a la Dirección de Operaciones de Producto para confirmarlo.

**Por confirmar: la lentitud del portal de la EPS.** Aparece 2 minutos después de que la memoria llega al 96%, así que parece una consecuencia de la sobrecarga del servidor. Pero el log de un solo bot no basta para descartar que el portal estuviera lento para todos. Le pediría a la Dirección de Operaciones de Producto los logs de los demás bots a esa misma hora, empezando por `bot_autorizaciones` (ver sección 4), para ver si también registraron el aviso.

## 2. Causa raíz

**El proceso del bot fue consumiendo casi toda la memoria del servidor `ec2-prod-rpa-03` mientras procesaba el lote, hasta que el sistema operativo lo mató (out of memory).** La memoria subió de 91% a 96% y a 99% en los 17 minutos previos a la caída. Al morir, el bot usaba 14.8 de 16 GB, el 92% del total.

El log no dice por qué creció el consumo. Lo más probable es un error de desarrollo que hace que el bot acumule memoria y se vuelva lento. Abriría un ticket al RPA developer para que revise y corrija lo que lo esté causando.

## 3. Qué es el mismo incidente y qué es independiente

**Mismo incidente: la base de datos `rpa-prod-db` deja de responder como consecuencia de la caída del bot.** Los errores de conexión solo aparecen después de la caída: el primero, 8 segundos más tarde. Su efecto fue impedir que el bot se recuperara, hasta agotar los 5 intentos. Cómo lo comprobé y qué falta confirmar está en la sección 5.

## 4. Qué parece un problema y no lo es, y qué no lo parece y sí lo es

**Parece un problema y no lo es:** PENDIENTE

**No lo parece y sí lo es:**
- **El log expone datos de pacientes.** Dos líneas DEBUG muestran el documento, el nombre y el diagnóstico sin enmascarar. Pasan desapercibidas porque esas facturas se radicaron bien. El log debería enmascarar esos datos.
- **El bot arranca antes de lo programado.** El tablero lo programa a las 02:00 y el log del 17 de octubre lo muestra arrancando a las 01:50:02 UTC, 10 minutos antes. No hay evidencia de que haya causado esta caída, pero puede traer problemas más adelante, por ejemplo si coincide con otro proceso. Le preguntaría a la Dirección de Operaciones de Producto si el adelanto es intencional.
- **El tablero no dice en qué zona horaria está.** El log sí lo indica. Sin ese dato, la misma ejecución se puede leer con 5 horas de diferencia e incluso en otro día. El tablero debería mostrar la zona de forma explícita.
- **`bot_autorizaciones` tarda el doble, pero nunca falla.** Su duración promedio pasó de 22 minutos en sus primeros tres días a 38 el 17 de octubre y a 44 el 19. Su tasa de éxito se mantiene en 100%, así que quien mire solo las fallas no lo nota. Para saber si se debe a la lentitud del portal de la EPS o a un cambio en el bot, pediría:
  - **A la Dirección de Operaciones de Producto:** los logs del bot, para ver si registra el mismo aviso de lentitud del portal.
  - **Al RPA developer:** si hizo algún cambio en el bot que haya entrado en vigencia el 17 de octubre.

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
- **Falta:** pedirle a la Dirección de Operaciones de Producto los logs del 18 y el 19, y preguntarle si otros bots usan la misma base, como `bot_autorizaciones`, que no falló esos días. Si la usan y funcionaron, la base estaba disponible para ellos y se descarta por completo una falla independiente.

**Zona horaria: ¿en qué hora está el tablero?**
- **Hipótesis:** está en UTC, como es habitual en los servidores.
- **Prueba:** busqué en el tablero la ejecución del log, que empezó el 17 de octubre a las 01:50 UTC (16 de octubre en Colombia) y duró 72.8 minutos.
- **Resultado:** coincide con UTC. El tablero la registra el 17 de octubre, fallida y con 73 minutos. El 16 de octubre aparece exitosa y con 70 minutos. Es un indicio fuerte, pero lo confirmaría con la Dirección de Operaciones de Producto.
