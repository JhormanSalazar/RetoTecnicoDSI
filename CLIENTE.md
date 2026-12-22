# Mensajes

## 3a. Escalamiento de las 7:50 a la Dirección de Operaciones de Producto

> Máximo 8 líneas. Es una persona técnica con otras diez cosas pendientes: en las dos primeras líneas debe quedar claro qué le pido, por qué es urgente y para cuándo.

URGENTE, equipo: necesito que aumenten la memoria de `ec2-prod-rpa-03`. El bot de radicación se quedó sin memoria (OOM) tres noches seguidas.\
Lo necesito antes de las 9:00 a. m. de hoy: el cliente tiene 1030 facturas represadas y su cierre de mes es el miércoles 21.

1. Los logs de `bot_radicacion_eps` anteriores al 17 de octubre, para ver el tamaño de los lotes.
2. Los logs de `bot_informes_internos` del 14 al 19 de octubre, para buscar más pistas del error de plantilla no encontrada.
3. Si otros bots usan la base `rpa-prod-db`, como `bot_autorizaciones`.
4. Los logs de `bot_autorizaciones` del 16 al 19 de octubre, para ver si registra la lentitud del portal de la EPS.

## 3b. Respuesta de las 8:00 a la coordinadora de facturación

> Respuesta a su correo de las 7:15 a.m. Máximo 8 líneas. Ella no es técnica y su equipo está esperando.

Buenos días:\
Te pido disculpas por no haberte avisado antes de la falla.\
Encontramos que la radicación se detuvo por un problema interno de nuestro bot de radicación. Ya lo identificamos y le pedimos al equipo encargado lo que el bot necesita para volver a funcionar.\
De la última ejecución, 812 cuentas sí se radicaron. Las 1030 restantes no se perdieron: están en espera para radicarse cuando el bot vuelva a funcionar.\
Sabemos que el cierre es el miércoles 21, y es nuestra prioridad.\
Aún no tengo una hora de solución. Te escribo a más tardar a las 9:30 a. m. con novedades, y con esa hora si ya la tengo.\
Muchas gracias,\
DSI - RPA Operations Analyst

## 3c. Reporte de las 11:00 a la coordinadora de facturación

> Máximo 15 líneas. Responde sus dos preguntas del chat (10:40 y 10:52) y trae lo que decidí. La Dirección de Operaciones de Producto confirmó que hoy aumentan la memoria del servidor, sin dar hora. Nadie más del cliente ha escrito.

PENDIENTE

**Qué decidí yo solo:** PENDIENTE

**Qué consulté antes de escribir, a quién y por qué:** PENDIENTE
