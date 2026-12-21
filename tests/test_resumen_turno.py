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

# El bot caido falla el dia 5. bot_nuevo solo corre ese dia.
TABLERO = f"""\
{COLUMNAS}
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-01,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-02,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-03,1,1,0,100%,60
bot_radicacion_eps,Clinica Inventada,Elite,diario 02:00,2030-01-04,0,0,0,-,-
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

    def test_bots_en_paralelo(self):
        dias, sin_ubicar = rt.bots_en_paralelo(self.filas)
        self.assertEqual([d["fecha"].day for d in dias], [1, 2, 3, 5])
        self.assertEqual(dias[0]["coinciden"], {"bot_fijo (Cliente 2)": 10})
        # bot_nuevo empieza a las 23:30 del dia 4 y termina a las 02:30 del dia 5.
        self.assertTrue(dias[3]["fallo"])
        self.assertEqual(
            dias[3]["coinciden"],
            {"bot_fijo (Cliente 2)": 15, "bot_nuevo (Cliente 2)": 30},
        )
        self.assertEqual(sin_ubicar, [("bot_frecuente (Cliente 2)", "cada 15 min")])

    def test_senala_los_que_solo_coinciden_en_dias_con_fallo(self):
        resumen = rt.resumen_anexo_b(TABLERO)
        self.assertIn("Coinciden solo en dias con fallo: bot_nuevo (Cliente 2)\n", resumen)

    def test_si_falta_la_duracion_usa_la_mayor_del_bot(self):
        sin_duracion = [l.replace("0%,91", "0%,-") for l in TABLERO]
        dias, _ = rt.bots_en_paralelo(rt.leer_tablero(sin_duracion))
        inicio, fin = dias[3]["ventana"]
        self.assertEqual((fin - inicio).total_seconds() / 60, 60)


class PruebasBuscarAnexo(unittest.TestCase):
    def test_encuentra_cada_archivo_por_su_encabezado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            Path(carpeta, "uno.txt").write_text("# ANEXO A - x", encoding="utf-8")
            Path(carpeta, "dos.csv").write_text(COLUMNAS, encoding="utf-8")
            self.assertEqual(rt.buscar_anexo(carpeta, "A").name, "uno.txt")
            self.assertEqual(rt.buscar_anexo(carpeta, "B").name, "dos.csv")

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
