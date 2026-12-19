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


class PruebasBuscarAnexo(unittest.TestCase):
    def test_encuentra_el_archivo_por_su_encabezado(self):
        with tempfile.TemporaryDirectory() as carpeta:
            Path(carpeta, "uno.txt").write_text("# ANEXO A - x", encoding="utf-8")
            Path(carpeta, "dos.txt").write_text("# ANEXO B - x", encoding="utf-8")
            self.assertEqual(rt.buscar_anexo(carpeta, "A").name, "uno.txt")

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
