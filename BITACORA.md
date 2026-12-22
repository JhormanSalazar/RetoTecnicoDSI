# Bitácora

## Herramienta de IA y forma de uso
Claude Code (modelo Claude Opus 5.5) en VS Code, como agente con acceso al repositorio. Sus instrucciones están en `CLAUDE.md` y sus bloqueos en `.claude/settings.json`. Las sesiones con el agente están en `ia/sesiones/`.

Las dos exportaciones en ia/sesiones/ son de la misma conversación con el agente. La primera (2026-12-20-225302-claude-tienes-prohibido-leer-listar-o-modificar.txt) cubre del 19 al 20 de diciembre, y la segunda (2026-12-22-151224-disculpa-vamos-a-hacer-unas-correcciones-sobre-e.txt) cubre del 21 al 22. La herramienta compactó parte de la conversación del 21 de diciembre, y esa parte no quedó en ninguna de las dos exportaciones.


## Qué hice con los datos de pacientes
- Le prohibí al agente leer, listar o modificar `anexos/`. Además de la instrucción escrita, hay una regla de permisos que lo bloquea. Se probó con comandos inofensivos y con un archivo inexistente.
- Del Anexo A le pasé una versión que limpié a mano, sin identificador, nombre, diagnóstico ni valor.
- Del Anexo B le pasé solo los nombres de las columnas y una fila con el cliente oculto.
- Del Anexo C le pasé el encabezado, la tabla de colas, líneas de la muestra de dead-letter y el correo del cliente. Ninguno tiene datos de pacientes.
- Yo ejecuto el script sobre los anexos. El agente solo lo prueba con datos inventados o con las copias que le pasé (el log limpio y la tabla de colas), en una carpeta temporal fuera del repositorio.
- El script oculta los datos de pacientes y cambia los clientes por `Cliente 1`, `Cliente 2`.

## Qué delegué y cómo lo dividí
| Tarea | Agente | Yo |
|---|---|---|
| Instrucciones (`CLAUDE.md`) | Redactó a partir de mi prompt | Definí las reglas y los límites |
| Script y pruebas, anexos A, B y C | Escribió el código y las pruebas | Di los formatos, las reglas y los límites, y lo corrí sobre los datos reales |
| Diagnóstico | Redactó, revisó cifras y cuestionó mis conclusiones | Armé la línea de tiempo y decidí cada conclusión |
| Triage y mensajes (`TRIAGE.md`, `CLIENTE.md`) | Mejoró la redacción de mis respuestas y señaló huecos | Decidí prioridades, plan, escalamientos y el contenido de cada mensaje |

### El script, punto por punto
Reglas generales: Python 3 con solo la biblioteca estándar, un solo script en la raíz y código simple, porque tengo que explicarlo y modificarlo en vivo. El agente no puede leer la carpeta de los anexos ni correr el script sobre ella, y no escribe el código de un anexo hasta que yo le dé su formato.

| Punto | Reglas y límites que le di | Qué salió y cuadró con mi análisis |
|---|---|---|
| Lectura | Cada anexo se reconoce por su nombre (`anexo_a.txt`, `anexo_b.csv`, `anexo_c.txt`) o, si no, por su encabezado | Lo corrí sobre los anexos reales |
| 1. Niveles y primer ERROR | Formato de línea del log; horas en UTC y Colombia en UTC-5; el bloque de líneas omitidas puede ocupar dos renglones | ERROR: 12 escritas + 187 omitidas. Primer ERROR: 17 oct 02:31:14 UTC, 16 oct 21:31:14 en Colombia |
| 2. Datos de pacientes | En la salida no puede aparecer ningún nombre, documento ni diagnóstico completo | Las 2 líneas con datos salen enmascaradas |
| 3. Duración | Último día más de 50% sobre el promedio de los tres primeros. Los clientes salen como `Cliente 1`, `Cliente 2` | Solo `bot_autorizaciones`: de 22 a 44 minutos (+100%) |
| 4. Tasa de éxito | Días por debajo de 100%, sin contar los días sin ejecuciones esperadas (vienen con 0 esperadas y tasa 0%) | 13 días: informes 5, facturación electrónica 5 y radicación 3. El kardex del fin de semana no sale |
| 5. Colas | Columnas separadas por espacios; la última puede tener espacios o `-`. Las dead-letter terminan en `.dlq`. Mensajes esperando = `mensajes_listos`. "Más de 100" no incluye el 100 | `q.radicacion.eps` con 1030 mensajes y sin consumidores, y `q.facturacion.electronica.dlq` con 3200. La de informes (18) no sale |

### Pruebas
- Van en `tests/` con `unittest` y usan solo datos inventados, nunca copiados de un anexo. Una comprueba que el enmascaramiento no deja pasar ningún nombre, documento ni diagnóstico.
- Yo pedí los casos límite del Anexo C: una dead-letter con exactamente 100 mensajes y una cola de trabajo con mensajes y un consumidor, que no deben salir. Los demás los propuso el agente: un aumento de justo 50% que no se lista, un día sin ejecuciones esperadas, un ERROR que en Colombia cae el día anterior y variantes de escritura de los datos de pacientes.

## Cómo verifiqué cada entrega
- Las pruebas automáticas usan datos inventados y pasan (24).
- El conteo de líneas por nivel se comparó con un conteo aparte hecho con `grep`, y coincidió.
- Verifiqué que la salida de los cinco puntos, de los anexos A, B y C, cuadrara con mi análisis previo hecho a mano (tabla de arriba). En el Anexo C, además, revisé que el código cumpliera cada regla que le di.
- Corrí el script sobre los anexos reales y la salida no mostró datos de pacientes ni nombres de clientes.
- Revisé a mano el tablero de ejecuciones (fechas, tasa de éxito, duración promedio y las demás columnas), el log del bot de radicación y el estado de colas del Anexo C. Mis conclusiones salen de cruzar esa información.

## Qué se corrigió en el camino
**Del agente:**
- Incluyó la palabra "anexos" en comandos de terminal y mi propia regla los bloqueó tres veces. En esos casos hizo el cambio con su herramienta de edición, que no toca la carpeta.
- Su argumento de la memoria liberada me llevó a tratar la base de datos como independiente. Después él mismo señaló que eso solo descarta la sobrecarga, no toda relación.
- Dijo que las 02:00 del tablero no coincidían con el log en ninguna zona horaria. Al cruzar fecha y duración, sí encajan con UTC, con 10 minutos de adelanto.
- En la línea de tiempo escribió "último mensaje" de la cola de informes. Era el mensaje más antiguo de su dead-letter.
- Dejó el bot de informes como si fallara todos los días desde el 14. Falló el 14, funcionó el 15 y desde el 16 falla todos los días, como muestran los jobs de su dead-letter.
- En las pruebas inventó `-` como tasa de un día sin ejecuciones esperadas. Cuando le confirmé que viene en 0%, corrigió la prueba y `CLAUDE.md`.

**Señalado por el agente y ajustado por mí:**
- En el diagnóstico, la causa del NIT estaba en la sección 2, que debe tener una sola causa raíz. La moví a la sección 3, como incidente independiente.
- "Todas las facturas del cliente" salía de una muestra. Lo cambié: el patrón se repite en los 3200 mensajes de la dead-letter.
- En el triage faltaba el nivel de servicio de cada bot. Agregué la columna y justifiqué por qué autorizaciones (Elite) queda en P2 y facturación (Critical) en P1.
- Los datos de pacientes en el log estaban en P2. Los subí a P1 por el riesgo de incumplimiento legal.
- El plan no tenía el correo de las 8:00 a la coordinadora que pide el enunciado. Quité el acuse de las 7:35 y puse esa respuesta a las 8:00.
- Los logs de informes no incluían el 14, el primer día de falla. Los pido del 14 al 19.
- El líder técnico no tenía hora en el plan, aunque le pido el contacto del cliente y quién ve la protección de datos. Ahora está a las 7:50.
- El mensaje a la Dirección de Operaciones de Producto (`CLIENTE.md`, 3a) afirmaba que el bot se quedó sin memoria tres noches seguidas y a la vez pedía los logs del 18 y el 19 para confirmarlo. Decidí no pedirlos, en ningún documento: me apoyo en la nota del Anexo A, que dice que esos días repiten el patrón del 17. Además, el mensaje no pedía lo mismo que el plan, y los alineé.
- "Limpiar los logs" mezclaba dos cosas. Ahora el ticket al RPA developer es para que el bot deje de escribir datos de pacientes, y los logs viejos los escalo a quien vea la protección de datos en DSI.
- El agente no podía verificar la cita "Anexo C, parte 5" de la nota del triage, porque no puede entrar a los anexos. La revisé yo directamente contra el anexo.
- En la llamada de las 3 a.m. agregué registrar cada intento de contacto, y aclaré que averiguo quién está por encima del líder técnico desde el primer día del turno.

**Mío:**
- Pensé que había más bots corriendo en el mismo servidor y que entre todos acumularon la memoria. Lo descarté: el log muestra que la memoria creció de forma progresiva durante la ejecución del bot (91%, 96%, 99%) y que al caer el propio bot usaba el 92%.
- Primero traté la falla de la base de datos como un problema independiente. Lo corregí: es una consecuencia de la caída del bot, porque los errores de conexión solo aparecen después de ella.
- Supuse que la base de datos estaba en el mismo servidor. Lo descarté.

**Del historial:**
- El commit `818adad` lleva `[agente]`, pero incluye la primera versión de `DIAGNOSTICO.md`, con mi línea de tiempo.
- El commit `6ec1d95` no lleva `[agente]`, pero el código del Anexo B que incluye lo escribió el agente.
- No los corregí para no reescribir la historia.

## Qué decidí sin consultarle a la IA
- El agente señaló la subida de duración de `bot_autorizaciones`; yo decidí cómo clasificarla y a quién preguntarle.
- Decidí quitar el análisis de bots en paralelo, porque partía de una hipótesis errónea.
- Qué preguntas hago, a quién y qué datos pido.
- Clasificar la falla de conexión con la base de datos como consecuencia de la caída del bot de radicación.

## Qué dejé por fuera
Por falta de tiempo, esto quedó por fuera:
- Preguntarle a la Dirección de Operaciones de Producto si el arranque 10 minutos antes de lo programado es intencional.
- Preguntarle al RPA developer si los 18 mensajes de la dead-letter de `bot_informes_internos` se deben a reintentos, cuando el tablero solo muestra 5 días fallidos.
- Definir quién revisa las dos condiciones del triage: subir `bot_autorizaciones` a P1 si su duración sigue subiendo el 20, y subir `bot_informes_internos` a P2 si su informe alimenta la labor de diagnóstico.
- Más ejemplos de cosas que parecen un problema y no lo son, como `q.autorizaciones`: tiene 268 mensajes esperando, pero 2 consumidores los están procesando.

## Tres reglas
Para alguien que entra mañana a un equipo que usa agentes de IA para operar sistemas en producción de clínicas:

1. **Delega el trabajo, no la decisión.** A un agente se le puede delegar el trabajo repetitivo, escribir código, proponer análisis, cuestionar tus decisiones, mejorar la redacción y sugerir mejoras. La conclusión y la decisión final siempre son tuyas.
2. **Hay cosas que nunca se delegan.** Al agente no se le delegan decisiones ni a quién escalar. Tampoco actúa sobre los sistemas: no reinicia servidores, no relanza bots y no envía mensajes a un cliente sin que tú los revises. No crea ni cambia sus propias reglas. Y nunca le pases datos de pacientes sin enmascarar.
3. **Verifica antes de usar lo que entrega.** Antes de pedirle algo, ten claro qué resultado debería salir, para poder compararlo. Cuando te entrega algo, comprueba que cumpla las reglas que le pusiste, que no haya inventado nada y que sea cierto frente a las fuentes de verdad: aquí, el tablero, los logs y las colas.
