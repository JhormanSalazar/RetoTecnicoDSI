# Instrucciones para el agente

## 1. Contexto
- Esto es una prueba técnica para el cargo de RPA Operations Analyst en DSI Factory.
- DSI Factory automatiza procesos críticos de clínicas e IPS: radicación de cuentas médicas ante las EPS, facturación electrónica y autorizaciones.
- Mi rol: soy la cara de DSI ante el equipo de facturación del cliente. Reporto sin que me lo pidan y decido con lo que sé en el momento.
- Escenario: lunes 19 de octubre, 7:30 a.m. Recibo el turno con tres anexos:
  - A: extracto del log del bot de radicación.
  - B: tablero de ejecuciones de 7 días.
  - C: estado de colas, muestra de dead-letter y correo del cliente.
- Los anexos son sintéticos, pero se tratan como datos reales de pacientes.
- Se entrega: README.md (máximo 10 líneas), DIAGNOSTICO.md, TRIAGE.md, CLIENTE.md, el script, las pruebas, SALIDA.txt, MEJORA.md (máximo 20 líneas) con lo que construya para ella, BITACORA.md, `ia/sesiones/` y este archivo.

## 2. Qué debe hacer el script
El script debe hacer seis cosas:
1. Del Anexo A: contar las líneas por nivel (DEBUG, INFO, WARN, ERROR, FATAL) y mostrar el primer ERROR con su hora en UTC y en hora de Colombia.
2. Del Anexo A: encontrar las líneas que traen datos de pacientes y mostrarlas enmascaradas. En la salida no puede aparecer ningún nombre, documento ni diagnóstico completo.
3. Del Anexo B: listar los bots cuya duración promedio del último día sube más de 50% frente al promedio de sus primeros tres días.
4. Del Anexo B: listar los días con tasa de éxito por debajo de 100%, sin contar los días en que no se esperaba ninguna ejecución.
5. Del Anexo C: listar las colas de trabajo con mensajes esperando y ningún consumidor, y las colas dead-letter con más de 100 mensajes.
6. Mejora (cruza los anexos B y C): alerta de colas por prioridad, según el nivel de servicio del bot de cada cola. Detalle en `MEJORA.md`.

## 3. Formatos de los anexos
No escribas el código que lee un anexo hasta que su formato esté aquí.
- Cada anexo se reconoce por su nombre: `anexo_a.txt`, `anexo_b.csv` y `anexo_c.txt`. Si no está con ese nombre, se reconoce por su encabezado.
- Anexo A (tomado de una copia que limpié a mano):
  - El archivo se reconoce por su encabezado, que dice `ANEXO A`. Las líneas de encabezado y notas empiezan con `#`.
  - Línea: `AAAA-MM-DD HH:MM:SS UTC NIVEL [componente] mensaje`. Las horas están en UTC. Colombia es UTC-5.
  - Datos de paciente: `payload=FE-00000 paciente_id=... nombre="..." dx=... valor=...`
  - Un bloque `[... N lineas identicas de "..." ...]` resume líneas omitidas y puede ocupar dos renglones.
- Anexo B: CSV separado por comas, una fila por bot y día.
  - Columnas: `bot,cliente,nivel_servicio,schedule_esperado,fecha,ejecuciones_esperadas,ejecuciones_ok,ejecuciones_error,tasa_exito,duracion_promedio_min`
  - Ejemplo: `bot_radicacion_eps,Oculto,Elite,diario 02:00,2026-10-13,1,1,0,100%,71`
  - El nombre del cliente no se muestra: sale como `Cliente 1`, `Cliente 2`.
  - Otros horarios: `cada 2h L-D`, `cada 4h L-D`. El archivo no dice a qué hora empiezan.
  - Supuesto: el horario está en UTC. El archivo no lo dice.
  - Un día sin ejecuciones esperadas trae `ejecuciones_esperadas` en 0 y `tasa_exito` en 0%, aunque nada haya fallado.
- Anexo C: estado de colas, muestra de dead-letter y correo del cliente.
  - El archivo se reconoce por su encabezado, que dice `ANEXO C`. Las líneas de encabezado empiezan con `#`.
  - La tabla de colas empieza en la línea de títulos `cola mensajes_listos sin_confirmar consumidores edad_mensaje_mas_antiguo` y termina en la primera línea en blanco.
  - Columnas separadas por espacios. La última (`edad_mensaje_mas_antiguo`) puede tener espacios y números, o `-` si la cola no tiene mensajes.
  - Una cola dead-letter termina en `.dlq`. Las demás son colas de trabajo.
  - Los mensajes esperando son los de `mensajes_listos`. "Más de 100" no incluye el 100.

## 4. Reglas técnicas
- Python 3, solo biblioteca estándar. No instales paquetes.
- Un solo script en la raíz. Las pruebas van en `tests/` con `unittest`.
- Código simple y fácil de leer: prefiero claridad antes que elegancia, porque tengo que explicarlo y modificarlo en vivo.
- El script lee los anexos desde la carpeta `anexos/` por defecto.

## 5. Qué puedes hacer y qué no
Puedes:
- Escribir y modificar el script y las pruebas.
- Cuestionar mi diagnóstico, mi triage y mis decisiones: señala huecos, contradicciones o algo que no esté comprobado.

NO puedes:
- No abras, leas, listes ni busques nada dentro de `anexos/`, con ninguna herramienta ni comando.
- No ejecutes el script sobre `anexos/`. Yo lo corro y genero SALIDA.txt.
- No hagas push ni reescribas la historia de git (nada de rebase, amend ni force).
- No inventes el formato de un anexo. Si algo no está en la sección 3, pregúntame.
- No escribas por mí el diagnóstico, el triage ni las decisiones. Son míos.

## 6. Commits
- Commits pequeños, un cambio por commit.
- Los tuyos llevan el prefijo `[agente]`. Los míos no.
- El mensaje explica qué cambió y por qué.

## 7. Verificación
- Corre las pruebas antes de decir que algo está listo, y muéstrame el resultado.
- Las pruebas usan solo datos ficticios creados en `tests/`, nunca copiados de un anexo.
- Al menos tres pruebas. Una comprueba que el enmascaramiento no deja pasar ningún nombre, documento ni diagnóstico.
- Si algo falla o no lo pudiste probar, dilo.
