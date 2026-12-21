# Triage

## 1. Tabla de prioridades

> **Nota:** el nivel de servicio determina la prioridad por defecto (Anexo C, parte 5). Que Elite esté por encima de Critical es un supuesto mío, que confirmaría con el líder técnico.

| Hallazgo | Nivel de servicio | Prioridad | Justificación | Orden de atención |
|---|---|---|---|---|
| Caída de `bot_radicacion_eps` por la memoria. La falla de la base de datos y la lentitud del portal de la EPS van dentro de este hallazgo, como consecuencias. | Elite | P1 | El proceso del bot está totalmente caído. El cliente tiene encima la fecha del cierre del miércoles 21, y esto significa pérdida de tiempo y dinero para ellos. | 1.º |
| `bot_facturacion_electronica`, con 3200 mensajes en la dead-letter por el NIT. | Critical | P1 | Es Critical, pero está fallando, y lo peor es que probablemente el cliente aún no lo sabe. La dead-letter acumula 3200 mensajes desde hace 4 días, y seguirá haciéndolo. Es un error que tiene que atenderse pronto, aunque el bot no falle por completo. | 2.º |
| `bot_autorizaciones`, con la duración subiendo. | Elite | P2 | Aunque es Elite, lo pongo en P2 porque sigue funcionando: no es un bloqueante ni le hace perder dinero al cliente. Presenta un aumento significativo en la duración de sus ejecuciones. Lo dejo en revisión: si sube de la misma forma el 20, lo paso a P1. | 3.º |
| El log de `bot_radicacion_eps` expone datos de pacientes. | Elite | P1 | Aunque no es un bloqueante dentro del bot de radicación, es muy importante arreglarlo, porque compromete la seguridad de los datos de los pacientes y tiene riesgo de incumplimiento legal. | 4.º (o se arregla junto con la causa raíz del bot de radicación) |
| `bot_informes_internos`. | Standard | P3 | Este bot no le está haciendo perder dinero a ningún cliente. Pero si este informe alimenta la labor de diagnóstico, lo subiría a P2. | 5.º |
| `bot_radicacion_eps` arranca 10 minutos antes de lo programado. | Elite | P3 | No es un bloqueante, ni le hace perder tiempo al cliente. | 6.º |
| El tablero no dice en qué zona horaria está. | — | P3 | No es urgente y puede solucionarse con una aclaración de la Dirección de Operaciones de Producto. | 7.º |
