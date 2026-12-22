# Mejora: alerta temprana de colas por prioridad

**Qué encontré:** hay bots que fallan en silencio. `bot_facturacion_electronica` muestra 92% de éxito en el tablero, pero su dead-letter acumula 3200 facturas rechazadas desde el 15 de octubre.

**Por qué este:** sin un aviso temprano, una falla silenciosa crece como una bola de nieve. El tablero mide ejecuciones, no mensajes, así que no la muestra. Con una alerta temprana, los incidentes se atienden antes.

**Qué hice:** agregué a `resumen_turno.py` la sección 6, "Alerta de colas por prioridad", que sale siempre. Cruza el estado de colas con el tablero:
- Asocia cada cola con su bot y con el nivel de servicio de su cliente.
- Alerta las colas de trabajo con mensajes y sin consumidores, y las dead-letter que superan el umbral de su nivel: Elite 0, Critical 10, Standard 100 y Standby 150.
- Ordena por nivel (Elite, Critical, Standard, Standby) y luego por cantidad de mensajes. Una cola sin bot conocido va primero.
- Marca "la tasa no lo refleja" cuando el bot de esa dead-letter tiene 90% o más de éxito.
- No muestra datos de pacientes ni nombres de clientes.

**Cómo lo comprobé:** 6 pruebas con datos inventados (umbrales exactos, orden, la marca y clientes ocultos), y pasan las 24 del script. Sobre los datos reales, la alerta muestra radicación (Elite, 1030 mensajes sin consumidores) y facturación electrónica (Critical, 3200 en la dead-letter, con la marca). Está en `SALIDA.txt`.

**Qué le falta:**
- Identificar bots y colas sin escribirlos a mano en el script.
- Ejecutarse de forma constante y avisar sola.
- Acordar los umbrales con el líder técnico.
