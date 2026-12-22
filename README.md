# Prueba técnica DSI Factory: turno del lunes 19 de octubre

- Correr el script (Python 3, solo biblioteca estándar): `python resumen_turno.py`
- Leer los anexos desde otra carpeta: `python resumen_turno.py OTRA_CARPETA`
- Correr las pruebas: `python -m unittest discover -s tests -v`
- Anexos: el script los espera en `anexos/` como `anexo_a.txt` (log), `anexo_b.csv` (tablero) y `anexo_c.txt` (colas). Si tienen otro nombre, los reconoce por su encabezado.
- La salida de la corrida sobre los anexos reales está en `SALIDA.txt`: los cinco puntos pedidos y la sección 6, la alerta de colas por prioridad (ver `MEJORA.md`).
- Entregables: `DIAGNOSTICO.md`, `TRIAGE.md`, `CLIENTE.md`, `MEJORA.md` y `BITACORA.md`.
- Las sesiones con el agente de IA están en `ia/sesiones/`.
