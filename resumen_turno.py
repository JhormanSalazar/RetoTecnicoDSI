"""Resumen del turno a partir de los anexos.

Uso:
    python resumen_turno.py              lee la carpeta anexos/
    python resumen_turno.py OTRA_CARPETA lee otra carpeta

Por ahora cubre el Anexo A. Los anexos B y C estan pendientes.
La salida no lleva tildes para que SALIDA.txt se lea igual en cualquier consola.
"""

import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

CARPETA_POR_DEFECTO = Path(__file__).parent / "anexos"
COLOMBIA = timezone(timedelta(hours=-5))  # Colombia no tiene horario de verano
NIVELES = ["DEBUG", "INFO", "WARN", "ERROR", "FATAL"]
OCULTO = "***"

# 2026-01-01 10:00:00 UTC INFO  [componente] mensaje
LINEA_LOG = re.compile(
    r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) UTC "
    r"(DEBUG|INFO|WARN|ERROR|FATAL)\s+\[([^\]]+)\] (.*)$"
)

# [... 187 lineas identicas de "..."
LINEAS_OMITIDAS = re.compile(r"\[\.\.\.\s*(\d+) l[ií]neas id[eé]nticas", re.IGNORECASE)

# Si una linea contiene alguna de estas palabras, se trata como dato de paciente.
DATOS_DE_PACIENTE = re.compile(
    r"paciente|nombre|\bdx\b|diagn[oó]stico|documento|c[eé]dula", re.IGNORECASE
)

# campo=valor o campo="valor". Un valor sin comillas llega hasta el siguiente campo.
CAMPO = re.compile(r'(\w+)=("[^"]*"|.*?)(?=\s+\w+=|\s*$)')
NUMERO_DE_FACTURA = re.compile(r"FE-\d+")


# ---------- Lectura ----------

def buscar_anexo(carpeta, letra):
    """Devuelve el archivo cuyo encabezado dice 'ANEXO <letra>'."""
    encabezado = re.compile(rf"^\W*ANEXO {letra}\b", re.IGNORECASE)
    encontrados = []
    for archivo in sorted(Path(carpeta).iterdir()):
        if archivo.is_file():
            primeras_lineas = leer_lineas(archivo)[:5]
            if any(encabezado.search(linea) for linea in primeras_lineas):
                encontrados.append(archivo)

    if len(encontrados) != 1:
        nombres = ", ".join(a.name for a in encontrados) or "ninguno"
        raise ValueError(f"Esperaba un solo archivo del Anexo {letra}. Encontre: {nombres}")
    return encontrados[0]


def leer_lineas(archivo):
    return archivo.read_text(encoding="utf-8-sig", errors="replace").splitlines()


# ---------- Anexo A: niveles y primer ERROR ----------

def contar_niveles(lineas):
    """Cuenta las lineas escritas en el log y, aparte, las que el log dice que omitio."""
    escritas = dict.fromkeys(NIVELES, 0)
    omitidas = dict.fromkeys(NIVELES, 0)
    ultimo_nivel = None
    for linea in lineas:
        log = LINEA_LOG.match(linea)
        bloque = LINEAS_OMITIDAS.search(linea)
        if log:
            ultimo_nivel = log.group(2)
            escritas[ultimo_nivel] += 1
        elif bloque and ultimo_nivel:
            # Son identicas a la linea anterior, asi que tienen su mismo nivel.
            omitidas[ultimo_nivel] += int(bloque.group(1))
    return escritas, omitidas


def primer_error(lineas):
    """Devuelve (hora UTC, hora Colombia, linea) del primer ERROR, o None."""
    for linea in lineas:
        log = LINEA_LOG.match(linea)
        if log and log.group(2) == "ERROR":
            hora_utc = datetime.strptime(log.group(1), "%Y-%m-%d %H:%M:%S")
            hora_utc = hora_utc.replace(tzinfo=timezone.utc)
            return hora_utc, hora_utc.astimezone(COLOMBIA), linea
    return None


# ---------- Anexo A: datos de pacientes ----------

def tiene_datos_de_paciente(linea):
    return DATOS_DE_PACIENTE.search(linea) is not None


def enmascarar(linea):
    """Oculta todo lo que no sabemos que es seguro mostrar.

    Solo deja visibles la hora, el nivel, el componente, los nombres de los
    campos y el numero de factura. El texto suelto se descarta.
    """
    log = LINEA_LOG.match(linea)
    if not log:
        return "[linea oculta: tiene datos de paciente y otro formato]"

    hora, nivel, componente, mensaje = log.groups()
    campos = []
    for campo, valor in CAMPO.findall(mensaje):
        es_factura = campo == "payload" and NUMERO_DE_FACTURA.fullmatch(valor)
        campos.append(f"{campo}={valor if es_factura else OCULTO}")

    visible = " ".join(campos) or "[mensaje oculto]"
    return f"{hora} UTC {nivel} [{componente}] {visible}"


def linea_segura(linea):
    """Toda linea del log que se imprima debe pasar por aqui."""
    return enmascarar(linea) if tiene_datos_de_paciente(linea) else linea


# ---------- Salida ----------

def resumen_anexo_a(lineas):
    salida = ["ANEXO A - LOG DEL BOT DE RADICACION", "", "1. Lineas por nivel"]
    escritas, omitidas = contar_niveles(lineas)
    for nivel in NIVELES:
        texto = f"   {nivel:<5} {escritas[nivel]}"
        if omitidas[nivel]:
            total = escritas[nivel] + omitidas[nivel]
            texto += f" escritas + {omitidas[nivel]} omitidas en el extracto = {total}"
        salida.append(texto)

    salida += ["", "   Primer ERROR"]
    error = primer_error(lineas)
    if error:
        hora_utc, hora_colombia, linea = error
        salida.append(f"   UTC:      {hora_utc:%Y-%m-%d %H:%M:%S}")
        salida.append(f"   Colombia: {hora_colombia:%Y-%m-%d %H:%M:%S}")
        salida.append(f"   Linea:    {linea_segura(linea)}")
    else:
        salida.append("   No hay lineas ERROR")

    con_datos = [linea for linea in lineas if tiene_datos_de_paciente(linea)]
    salida += ["", f"2. Lineas con datos de pacientes (enmascaradas): {len(con_datos)}"]
    salida += [f"   {enmascarar(linea)}" for linea in con_datos]
    return "\n".join(salida)


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else CARPETA_POR_DEFECTO
    try:
        anexo_a = buscar_anexo(carpeta, "A")
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(resumen_anexo_a(leer_lineas(anexo_a)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
