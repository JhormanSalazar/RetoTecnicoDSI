# Mensajes

## 3a. Escalamiento de las 7:50 a la Dirección de Operaciones de Producto

> Máximo 8 líneas. Es una persona técnica con otras diez cosas pendientes: en las dos primeras líneas debe quedar claro qué le pido, por qué es urgente y para cuándo.

URGENTE, equipo: necesito que aumenten la memoria de `ec2-prod-rpa-03`. El bot de radicación se quedó sin memoria (OOM) tres noches seguidas.\
Lo necesito antes de las 9:00 a. m. de hoy: el cliente tiene 1030 facturas represadas y su cierre de facturación es el miércoles 21.

1. Los logs de `bot_radicacion_eps` del 13 al 16 de octubre, para que el RPA developer revise el tamaño de los lotes.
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
DSI Factory, RPA Operations Analyst

## 3c. Reporte de las 11:00 a la coordinadora de facturación

> Máximo 15 líneas. Responde sus dos preguntas del chat (10:40 y 10:52) y trae lo que decidí. La Dirección de Operaciones de Producto confirmó que hoy aumentan la memoria del servidor, sin dar hora. Nadie más del cliente ha escrito.

Como te conté a las 9:30, seguimos con el caso. Te cuento cómo vamos:\
Sobre radicar a mano: por ahora no pongas a las dos personas a hacerlo. El bot va a volver a procesar esas mismas cuentas, y si tu equipo las radica al mismo tiempo, una misma cuenta podría quedar radicada dos veces.\
El equipo encargado me confirmó que hoy le aumentan la memoria al servidor del bot, que es lo que necesita para volver a correr. Apenas la suban, lo corremos ese mismo día y yo estoy pendiente mientras corre. Le tomará alrededor de una hora radicar las 1030 cuentas pendientes.\
Si mañana martes a las 7:30 a. m. siguen pendientes, te paso la lista exacta de cuentas por radicar y tu equipo las radica a mano. Así nadie duplica nada y les quedan el martes y el miércoles completos.\
Para planearlo bien: ¿a qué hora es el cierre del miércoles?\
Sobre el descuento: eso no lo decido yo. Ya se lo pasé a la persona que maneja el contrato con ustedes, y te respondo hoy antes de las 5:00 p. m.\
Te aviso apenas vuelva a correr, y a las 3:00 p. m. te cuento cómo vamos aunque no haya novedad.\
DSI Factory, RPA Operations Analyst

**Qué decidí yo solo:** que su equipo no radique a mano por ahora y que el plan B arranque el martes a las 7:30 a. m., con la lista exacta de cuentas.\
**Qué consulté y a quién:** le pregunté al líder técnico quién maneja el contrato del cliente, para pasarle lo del descuento.\
**Por qué:** el descuento es una decisión del contrato, no de operaciones, y no quería prometer ni negar algo que no me corresponde.
