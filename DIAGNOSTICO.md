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
| 02:31:14 | 21:31:14 | El servidor se queda sin memoria y el sistema mata el proceso del bot. Última factura confirmada: FE-89013. |
| 02:31:15 | 21:31:15 | El supervisor detecta la caída y reinicia el worker (intento 1 de 5). |
| 02:31:22 | 21:31:22 | Primer fallo de conexión con la base de datos `rpa-prod-db`. |
| 02:31:22 a 03:02:49 | 21:31:22 a 22:02:49 | Durante 31 minutos el worker no logra conectarse a la base de datos, aun con los reinicios. |
| 03:02:49 | 22:02:49 | Se alcanza el máximo de reintentos y el supervisor detiene el bot con 812 de 1842 facturas radicadas. |
| 03:02:50 | 22:02:50 | La ejecución termina en estado FAILED. |

**18 y 19 de octubre:** según la nota del Anexo A, el log de esos días contiene el mismo patrón y el bot no volvió a completar una ejecución.

## 2. Causa raíz

PENDIENTE

## 3. Qué es el mismo incidente y qué es independiente

PENDIENTE

## 4. Qué parece un problema y no lo es, y qué no lo parece y sí lo es

PENDIENTE

## 5. Cómo lo comprobé

PENDIENTE
