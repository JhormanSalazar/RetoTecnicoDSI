"""Pruebas con datos inventados. Ninguna linea viene de un anexo real.

Correr desde la raiz:  python -m unittest discover -s tests -v
"""

import tempfile
import unittest
from pathlib import Path

import resumen_turno as rt

# Nombre, documento y diagnostico inventados que nunca deben salir.
SECRETOS = ["Zutana", "Perengana", "99900011", "Z99.9", "gripa", "imaginaria"]

LOG = """\
# ANEXO A - log inventado
# Zona horaria del log: UTC

2030-01-02 03:00:00 UTC INFO  [worker-9] Inicio
2030-01-02 03:00:01 UTC DEBUG [worker-9] payload=FE-10001 paciente_id=CC99900011 nombre="Zutana Perengana" dx=Z99.9 valor=5000
2030-01-02 03:00:02 UTC WARN  [monitor] Memoria alta
2030-01-02 03:00:03 UTC ERROR [worker-9] fallo uno
2030-01-02 03:00:04 UTC ERROR [worker-9] fallo dos

      [... 10 lineas identicas de "fallo
          dos" entre 03:00:04 y 03:00:09 ...]

2030-01-02 03:00:10 UTC FATAL [supervisor] Fin
""".splitlines()


def linea_debug(mensaje):
    return f"2030-01-02 03:00:01 UTC DEBUG [worker-9] {mensaje}"


class PruebasNiveles(unittest.TestCase):
    def test_cuenta_escritas_y_omitidas_por_separado(self):
        escritas, omitidas = rt.contar_niveles(LOG)
        self.assertEqual(
            escritas, {"DEBUG": 1, "INFO": 1, "WARN": 1, "ERROR": 2, "FATAL": 1}
        )
        self.assertEqual(
            omitidas, {"DEBUG": 0, "INFO": 0, "WARN": 0, "ERROR": 10, "FATAL": 0}
        )

    def test_primer_error_en_colombia_cae_el_dia_anterior(self):
        utc, colombia, linea = rt.primer_error(LOG)
        self.assertEqual(f"{utc:%Y-%m-%d %H:%M:%S}", "2030-01-02 03:00:03")
        self.assertEqual(f"{colombia:%Y-%m-%d %H:%M:%S}", "2030-01-01 22:00:03")
        self.assertIn("fallo uno", linea)

    def test_log_sin_errores(self):
        self.assertIsNone(rt.primer_error(["2030-01-02 03:00:00 UTC INFO  [x] ok"]))


class PruebasEnmascaramiento(unittest.TestCase):
    def assert_sin_secretos(self, texto):
        for secreto in SECRETOS:
            self.assertNotIn(secreto.lower(), texto.lower())

    def test_el_resumen_completo_no_muestra_ningun_dato(self):
        resumen = rt.resumen_anexo_a(LOG)
        self.assert_sin_secretos(resumen)
        self.assertIn("payload=FE-10001 paciente_id=*** nombre=*** dx=***", resumen)

    def test_variantes_de_escritura(self):
        mensajes = [
            "nombre=Zutana Perengana dx=gripa imaginaria valor=1",  # sin comillas
            'paciente_id=99900011 nombre="Zutana Perengana',  # comilla sin cerrar
            'dx="gripa imaginaria" nombre="Zutana"',  # otro orden
            "payload=FE-1 Zutana paciente_id=99900011",  # texto junto a la factura
            "payload=FE-1 nombre=Zutana otro_campo=99900011",  # campo desconocido
            "Paciente Zutana Perengana, documento 99900011",  # texto libre
            "Zutana tiene dx=Z99.9",  # texto antes del campo
        ]
        for mensaje in mensajes:
            with self.subTest(mensaje=mensaje):
                linea = linea_debug(mensaje)
                self.assertTrue(rt.tiene_datos_de_paciente(linea))
                self.assert_sin_secretos(rt.enmascarar(linea))

    def test_linea_con_otro_formato_se_oculta_completa(self):
        self.assert_sin_secretos(rt.linea_segura("nombre: Zutana dx: gripa"))

    def test_un_primer_error_con_datos_tambien_se_enmascara(self):
        error = '2030-01-02 03:00:03 UTC ERROR [w] nombre="Zutana" dx=Z99.9'
        self.assert_sin_secretos(rt.resumen_anexo_a([error]))

    def test_linea_sin_datos_no_cambia(self):
        linea = "2030-01-02 03:00:00 UTC INFO  [worker-9] Procesando FE-10001 estado=OK"
        self.assertEqual(rt.linea_segura(linea), linea)


COLUMNAS = (
    "bot,cliente,nivel_servicio,schedule_esperado,fecha,ejecuciones_esperadas,"
    "ejecuciones_ok,ejecuciones_error,tasa_exito,duracion_promedio_min"
)

# bot_radicacion_eps no se esperaba el dia 4 y falla el 5. bot_nuevo tiene un solo dia.
# Un dia sin ejecuciones esperadas trae tasa 0% aunque nada haya fallado.
TABLERO = f"""\
{COLUMNAS}
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-01,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-02,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-03,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-04,0,0,0,0%,-
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-05,1,0,1,0%,91
bot_fijo,IPS Ficticia,Basico,diario 02:30,2030-01-01,1,1,0,100%,10
bot_fijo,IPS Ficticia,Basico,diario 02:30,2030-01-02,1,1,0,100%,10
bot_fijo,IPS Ficticia,Basico,diario 02:30,2030-01-03,1,1,0,100%,10
bot_fijo,IPS Ficticia,Basico,diario 02:30,2030-01-05,1,1,0,100%,15
bot_nuevo,IPS Ficticia,Basico,diario 23:30,2030-01-04,1,1,0,100%,180
bot_lejano,IPS Ficticia,Basico,diario 15:00,2030-01-05,1,1,0,100%,30
bot_frecuente,IPS Ficticia,Basico,cada 15 min,2030-01-05,96,95,1,99%,2
""".splitlines()


class PruebasTablero(unittest.TestCase):
    def setUp(self):
        self.filas = rt.leer_tablero(TABLERO)

    def test_el_resumen_no_muestra_nombres_de_clientes(self):
        resumen = rt.resumen_anexo_b(TABLERO)
        self.assertNotIn("Inventada", resumen)
        self.assertNotIn("Ficticia", resumen)
        self.assertIn("bot_radicacion_eps (Cliente 1)", resumen)

    def test_subida_de_duracion_mayor_a_50_por_ciento(self):
        subidas, sin_datos = rt.subidas_de_duracion(self.filas)
        # bot_fijo sube justo 50% (de 10 a 15), asi que no debe aparecer.
        self.assertEqual([s[0] for s in subidas], ["bot_radicacion_eps (Cliente 1)"])
        self.assertAlmostEqual(subidas[0][3], 51.67, places=2)
        self.assertIn("bot_nuevo (Cliente 2)", sin_datos)

    def test_dias_con_fallas_ignora_dias_sin_ejecuciones_esperadas(self):
        fallas = [(f["bot"], f["fecha"].day) for f in rt.dias_con_fallas(self.filas)]
        self.assertEqual(
            fallas,
            [("bot_radicacion_eps (Cliente 1)", 5), ("bot_frecuente (Cliente 2)", 5)],
        )


# Colas inventadas. Cada una prueba un caso:
# q.prueba.caida        mensajes y 0 consumidores       -> se lista
# q.prueba.atendida     mensajes y 1 consumidor         -> no se lista
# q.prueba.vacia        0 mensajes y 0 consumidores     -> no se lista
# q.prueba.limite.dlq   exactamente 100 mensajes        -> no se lista
# q.prueba.llena.dlq    101 mensajes                    -> se lista
# Lo que va despues de la linea en blanco no es parte de la tabla.
COLAS = """\
# ANEXO C - prueba
cola                     mensajes_listos  sin_confirmar  consumidores  edad_mensaje_mas_antiguo
q.prueba.caida                        25              0             0   1 dia 3 horas
q.prueba.atendida                     40              2             1   5 minutos
q.prueba.vacia                         0              0             0   -
q.prueba.limite.dlq                  100              0             0   2 horas
q.prueba.llena.dlq                   101              0             0   3 dias 4 horas

q.no.es.tabla                        999              0             0   1 hora
""".splitlines()


class PruebasColas(unittest.TestCase):
    def setUp(self):
        self.colas = rt.leer_colas(COLAS)

    def test_lee_la_tabla_hasta_la_linea_en_blanco(self):
        self.assertEqual(len(self.colas), 5)
        self.assertEqual(self.colas[0]["edad"], "1 dia 3 horas")
        self.assertEqual(self.colas[2]["edad"], "-")

    def test_colas_de_trabajo_sin_consumidor(self):
        # La atendida tiene un consumidor y la vacia no tiene mensajes: no salen.
        # Las .dlq tampoco, aunque no tengan consumidores.
        nombres = [cola["nombre"] for cola in rt.colas_sin_consumidor(self.colas)]
        self.assertEqual(nombres, ["q.prueba.caida"])

    def test_dead_letter_con_mas_de_100_mensajes(self):
        # La que tiene exactamente 100 no sale.
        nombres = [cola["nombre"] for cola in rt.dead_letter_llenas(self.colas)]
        self.assertEqual(nombres, ["q.prueba.llena.dlq"])


class PruebasBuscarAnexo(unittest.TestCase):
    def test_encuentra_cada_archivo_por_su_encabezado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            Path(carpeta, "uno.txt").write_text("# ANEXO A - x", encoding="utf-8")
            Path(carpeta, "dos.csv").write_text(COLUMNAS, encoding="utf-8")
            Path(carpeta, "tres.txt").write_text("#####\n# ANEXO C - x", encoding="utf-8")
            self.assertEqual(rt.buscar_anexo(carpeta, "A").name, "uno.txt")
            self.assertEqual(rt.buscar_anexo(carpeta, "B").name, "dos.csv")
            self.assertEqual(rt.buscar_anexo(carpeta, "C").name, "tres.txt")

    def test_encuentra_cada_archivo_por_su_nombre(self):
        with tempfile.TemporaryDirectory() as carpeta:
            # Sin encabezado: solo el nombre los identifica.
            for nombre in ["anexo_a.txt", "anexo_b.csv", "anexo_c.txt"]:
                Path(carpeta, nombre).write_text("contenido inventado", encoding="utf-8")
            self.assertEqual(rt.buscar_anexo(carpeta, "A").name, "anexo_a.txt")
            self.assertEqual(rt.buscar_anexo(carpeta, "B").name, "anexo_b.csv")
            self.assertEqual(rt.buscar_anexo(carpeta, "C").name, "anexo_c.txt")

    def test_el_nombre_gana_sobre_el_encabezado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            Path(carpeta, "anexo_a.txt").write_text("# ANEXO A", encoding="utf-8")
            Path(carpeta, "otro.txt").write_text("# ANEXO A", encoding="utf-8")
            self.assertEqual(rt.buscar_anexo(carpeta, "A").name, "anexo_a.txt")

    def test_avisa_si_falta_o_si_hay_dos(self):
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(ValueError):
                rt.buscar_anexo(carpeta, "A")
            Path(carpeta, "uno.txt").write_text("# ANEXO A", encoding="utf-8")
            Path(carpeta, "dos.txt").write_text("# ANEXO A", encoding="utf-8")
            with self.assertRaises(ValueError):
                rt.buscar_anexo(carpeta, "A")


if __name__ == "__main__":
    unittest.main()
