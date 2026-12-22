# Bitácora

## Herramienta de IA y forma de uso
Claude Code (modelo Claude Opus 5.5) en VS Code, como agente con acceso al repositorio. Sus instrucciones están en `CLAUDE.md` y sus bloqueos en `.claude/settings.json`.

## Qué hice con los datos de pacientes
- Le prohibí al agente leer, listar o modificar `anexos/`. Además de la instrucción escrita, hay una regla de permisos que lo bloquea. Se probó con comandos inofensivos y con un archivo inexistente.
- Del Anexo A le pasé una versión que limpié a mano, sin identificador, nombre, diagnóstico ni valor.
- Del Anexo B le pasé solo los nombres de las columnas y una fila con el cliente oculto.
- Yo ejecuto el script sobre los anexos. El agente solo lo prueba con datos inventados o con el log limpio.
- El script oculta los datos de pacientes y cambia los clientes por `Cliente 1`, `Cliente 2`.

## Qué delegué y cómo lo dividí
| Tarea | Agente | Yo |
|---|---|---|
| Instrucciones (`CLAUDE.md`) | Redactó a partir de mi prompt | Definí las reglas y los límites |
| Script y pruebas, anexos A y B | Escribió el código y las pruebas | Di los formatos y lo corrí sobre los datos reales |
| Diagnóstico | Redactó, revisó cifras y cuestionó mis conclusiones | Armé la línea de tiempo y decidí cada conclusión |

## Cómo verifiqué cada entrega
- Las pruebas automáticas usan datos inventados y pasan (13 hasta ahora).
- El conteo de líneas por nivel se comparó con un conteo aparte hecho con `grep`, y coincidió.
- Corrí el script sobre los anexos reales y la salida no mostró datos de pacientes ni nombres de clientes.
- Revisé a mano el tablero de ejecuciones (fechas, tasa de éxito, duración promedio y las demás columnas), el log del bot de radicación y el estado de colas del Anexo C. Mis conclusiones salen de cruzar esa información.

## Qué se corrigió en el camino
**Del agente:**
- Incluyó la palabra "anexos" en comandos de terminal y mi propia regla los bloqueó dos veces.
- Su argumento de la memoria liberada me llevó a tratar la base de datos como independiente. Después él mismo señaló que eso solo descarta la sobrecarga, no toda relación.
- Dijo que las 02:00 del tablero no coincidían con el log en ninguna zona horaria. Al cruzar fecha y duración, sí encajan con UTC, con 10 minutos de adelanto.

**Señalado por el agente y ajustado en `TRIAGE.md` y `CLIENTE.md`:**
- El plan no tenía el correo de las 8:00 a la coordinadora que pide el enunciado. Quité el acuse de las 7:35 y puse esa respuesta a las 8:00.
- El mensaje a la Dirección de Operaciones de Producto (`CLIENTE.md`, 3a) afirmaba que el bot se quedó sin memoria tres noches seguidas y a la vez pedía los logs del 18 y el 19 para confirmarlo. Decidí no pedirlos, en ningún documento: me apoyo en la nota del Anexo A, que dice que esos días repiten el patrón del 17.
- "Limpiar los logs" mezclaba dos cosas. Ahora el ticket al RPA developer es para que el bot deje de escribir datos de pacientes, y los logs viejos los escalo a quien vea la protección de datos en DSI.

**Mío:**
- Pensé que había más bots corriendo en el mismo servidor y que entre todos acumularon la memoria. Lo descarté: el log muestra que la memoria creció de forma progresiva durante la ejecución del bot (91%, 96%, 99%) y que al caer el propio bot usaba el 92%.
- Primero traté la falla de la base de datos como un problema independiente. Lo corregí: es una consecuencia de la caída del bot, porque los errores de conexión solo aparecen después de ella.
- Supuse que la base de datos estaba en el mismo servidor. Lo descarté.

**Del historial:**
- El commit `818adad` lleva `[agente]`, pero incluye la primera versión de `DIAGNOSTICO.md`, con mi línea de tiempo.
- El commit `6ec1d95` no lleva `[agente]`, pero el código del Anexo B que incluye lo escribió el agente.
- No los corregí para no reescribir la historia.

## Hipótesis, supuestos y preguntas abiertas
| Tema | Qué sé o supongo | A quién le pregunto |
|---|---|---|
| Falla de la base de datos | Hipótesis comprobada con el log del bot: es consecuencia de su caída. Los errores de conexión solo aparecen después, y según la nota el patrón se repite el 18 y el 19, lo que no es azar. Falta saber si otros bots usan la misma base, como `bot_autorizaciones` | Dirección de Operaciones de Producto |
| Logs del 18 y 19 de octubre | Cerrado: me apoyo en la nota, que dice que repiten el patrón del 17. No pido los logs | — |
| Zona horaria del tablero | Supuesto: UTC. El archivo no lo dice, pero la ejecución del 17 de octubre coincide en fecha y duración con el log | Dirección de Operaciones de Producto |
| Arranque 10 minutos antes | No sé si es intencional | Dirección de Operaciones de Producto |
| Bots cada 2 y cada 4 horas | No sé a qué hora exacta corren ni en qué servidor | Dirección de Operaciones de Producto |
| Lentitud del portal de la EPS | Parece consecuencia de la memoria. Pido los logs de los otros bots a esa hora | Dirección de Operaciones de Producto |
| Duración de `bot_autorizaciones` | No sé si hubo un cambio en el bot el 17 de octubre | RPA developer |
| Memoria del bot de radicación | Lo más probable es un error de desarrollo. Abro un ticket para que lo revise y lo corrija | RPA developer |
| NIT de `bot_facturacion_electronica` | Los 3200 mensajes de su dead-letter repiten `BUSINESS_RULE_INVALID_NIT`. No sé si el NIT viene del cliente o de algo interno de DSI, ni si cambió algo en el bot desde el 15 de octubre. Abro un ticket | RPA developer |

## Qué decidí sin consultarle a la IA
- El agente señaló la subida de duración de `bot_autorizaciones`; yo decidí cómo clasificarla y a quién preguntarle.
- Decidí quitar el análisis de bots en paralelo, porque partía de una hipótesis errónea.
- Qué preguntas hago, a quién y qué datos pido.
- Clasificar la falla de conexión con la base de datos como consecuencia de la caída del bot de radicación.

## Qué dejé por fuera
Por falta de tiempo, estos pedidos no entraron en el plan de las primeras 2 horas (`TRIAGE.md`):
- Preguntarle a la Dirección de Operaciones de Producto si el arranque 10 minutos antes de lo programado es intencional.
- Preguntarle al RPA developer si los 18 mensajes de la dead-letter de `bot_informes_internos` se deben a reintentos, cuando el tablero solo muestra 5 días fallidos.

## Tres reglas
PENDIENTE
