"""Resumen del turno a partir de los anexos.

Uso:
    python resumen_turno.py              lee la carpeta anexos/
    python resumen_turno.py OTRA_CARPETA lee otra carpeta

La salida no lleva tildes para que SALIDA.txt se lea igual en cualquier consola.
"""

import csv
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

CARPETA_POR_DEFECTO = Path(__file__).parent / "anexos"
COLOMBIA = timezone(timedelta(hours=-5))  # Colombia no tiene horario de verano
NIVELES = ["DEBUG", "INFO", "WARN", "ERROR", "FATAL"]
OCULTO = "***"
AUMENTO_MAXIMO = 50  # porcentaje
MAXIMO_DEAD_LETTER = 100  # mensajes; una cola con exactamente 100 no se lista

# Mejora: alerta de colas por prioridad.
# Una dead-letter alerta si tiene MAS mensajes que el umbral de su nivel de servicio.
UMBRAL_POR_NIVEL = {"Elite": 0, "Critical": 10, "Standard": 100, "Standby": 150}
# Orden de prioridad. Un nivel que no esta aqui se trata como desconocido:
# va primero y usa el umbral mas estricto, para que nunca quede escondido.
ORDEN_DE_NIVELES = ["Desconocido", "Elite", "Critical", "Standard", "Standby"]
TASA_QUE_NO_REFLEJA = 90  # porcentaje: con esta tasa o mas, el tablero parece sano
# A que bot pertenece cada cola. No se deduce del nombre porque no siempre cuadra.
COLA_A_BOT = {
    "q.radicacion.eps": "bot_radicacion_eps",
    "q.facturacion.electronica": "bot_facturacion_electronica",
    "q.facturacion.electronica.dlq": "bot_facturacion_electronica",
    "q.autorizaciones": "bot_autorizaciones",
    "q.kardex": "bot_kardex_medicamentos",
    "q.informes.internos.dlq": "bot_informes_internos",
}

# Nombre de archivo de cada anexo. Si no existe, se busca por el encabezado.
NOMBRES = {"A": "anexo_a.txt", "B": "anexo_b.csv", "C": "anexo_c.txt"}

# Como se reconoce cada archivo por sus primeras lineas.
ENCABEZADOS = {"A": r"^\W*ANEXO A\b", "B": r"^bot,cliente,", "C": r"^\W*ANEXO C\b"}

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
    """Devuelve el archivo del anexo pedido.

    Primero lo busca por su nombre (anexo_a.txt, ...). Si no existe, busca el
    unico archivo cuyo encabezado corresponde a ese anexo.
    """
    por_nombre = Path(carpeta) / NOMBRES[letra]
    if por_nombre.is_file():
        return por_nombre

    encabezado = re.compile(ENCABEZADOS[letra], re.IGNORECASE)
    encontrados = []
    for archivo in sorted(Path(carpeta).iterdir()):
        if archivo.is_file():
            primeras_lineas = leer_lineas(archivo)[:20]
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


# ---------- Anexo B: lectura del tablero ----------

def numero(texto):
    """Convierte '71' o '100%' en numero. Si no hay un numero, devuelve None."""
    try:
        return float((texto or "").strip().rstrip("%").replace(",", "."))
    except ValueError:
        return None


def leer_tablero(lineas):
    """Lee el CSV y cambia el nombre de cada cliente por 'Cliente 1', 'Cliente 2'..."""
    inicio = next(i for i, linea in enumerate(lineas) if linea.startswith("bot,cliente,"))
    datos = [l for l in lineas[inicio:] if l.strip() and not l.startswith("#")]

    alias = {}
    filas = []
    for fila in csv.DictReader(datos):
        cliente = fila["cliente"].strip()
        alias.setdefault(cliente, f"Cliente {len(alias) + 1}")
        filas.append({
            "bot": f"{fila['bot'].strip()} ({alias[cliente]})",
            "nombre": fila["bot"].strip(),
            "nivel": fila["nivel_servicio"].strip(),
            "horario": fila["schedule_esperado"].strip(),
            "fecha": datetime.strptime(fila["fecha"].strip(), "%Y-%m-%d"),
            "esperadas": numero(fila["ejecuciones_esperadas"]) or 0,
            "ok": numero(fila["ejecuciones_ok"]) or 0,
            "error": numero(fila["ejecuciones_error"]) or 0,
            "tasa": numero(fila["tasa_exito"]),
            "duracion": numero(fila["duracion_promedio_min"]),
        })
    return sorted(filas, key=lambda fila: fila["fecha"])


def agrupar_por_bot(filas):
    grupos = {}
    for fila in filas:
        grupos.setdefault(fila["bot"], []).append(fila)
    return grupos


# ---------- Anexo B: duracion y tasa de exito ----------

def subidas_de_duracion(filas):
    """Compara el ultimo dia de cada bot con el promedio de sus primeros tres.

    Solo usa dias con duracion mayor que cero: un dia sin ejecucion no tiene
    duracion y bajaria el promedio.
    """
    subidas = []
    sin_datos = []
    for bot, dias in agrupar_por_bot(filas).items():
        con_duracion = [dia for dia in dias if dia["duracion"]]
        if len(con_duracion) < 4:
            sin_datos.append(bot)
            continue
        promedio = sum(dia["duracion"] for dia in con_duracion[:3]) / 3
        ultimo = con_duracion[-1]
        aumento = (ultimo["duracion"] / promedio - 1) * 100
        if aumento > AUMENTO_MAXIMO:
            subidas.append((bot, promedio, ultimo, aumento))
    return subidas, sin_datos


def dias_con_fallas(filas):
    """Dias con tasa menor a 100%, o sin tasa, en los que se esperaba ejecutar."""
    return [
        fila for fila in filas
        if fila["esperadas"] > 0 and (fila["tasa"] is None or fila["tasa"] < 100)
    ]


# ---------- Anexo C: estado de colas ----------

def leer_colas(lineas):
    """Lee la tabla de colas.

    Empieza en la linea de titulos (cola mensajes_listos ...) y termina en la
    primera linea en blanco. Las columnas van separadas por espacios. Solo la
    ultima, la edad del mensaje mas antiguo, puede tener espacios por dentro.
    """
    titulos = [i for i, linea in enumerate(lineas) if linea.split()[:2] == ["cola", "mensajes_listos"]]
    if not titulos:
        raise ValueError("No encontre la tabla de colas en el Anexo C")

    colas = []
    for linea in lineas[titulos[0] + 1:]:
        if not linea.strip():
            break
        partes = linea.split(maxsplit=4)
        nombre, listos, sin_confirmar, consumidores = partes[:4]
        colas.append({
            "nombre": nombre,
            "listos": int(listos),
            "sin_confirmar": int(sin_confirmar),
            "consumidores": int(consumidores),
            "edad": partes[4].strip() if len(partes) > 4 else "-",
        })
    return colas


def es_dead_letter(cola):
    return cola["nombre"].endswith(".dlq")


def colas_sin_consumidor(colas):
    """Colas de trabajo con mensajes listos esperando y ningun consumidor."""
    return [
        cola for cola in colas
        if not es_dead_letter(cola) and cola["listos"] > 0 and cola["consumidores"] == 0
    ]


def dead_letter_llenas(colas):
    """Colas dead-letter con mas de MAXIMO_DEAD_LETTER mensajes listos."""
    return [
        cola for cola in colas
        if es_dead_letter(cola) and cola["listos"] > MAXIMO_DEAD_LETTER
    ]


# ---------- Mejora: alerta de colas por prioridad ----------

def datos_por_bot(filas):
    """Para cada bot del tablero: su etiqueta con el cliente oculto, su nivel y su tasa.

    La tasa es la del ultimo dia en que se esperaba que corriera. Un dia sin
    ejecuciones esperadas trae 0% y haria parecer que fallo.
    """
    bots = {}
    for fila in filas:  # vienen ordenadas por fecha, asi que la ultima gana
        dato = bots.setdefault(fila["nombre"], {"tasa": None})
        dato["etiqueta"] = fila["bot"]
        dato["nivel"] = fila["nivel"]
        if fila["esperadas"] > 0:
            dato["tasa"] = fila["tasa"]
    return bots


def nivel_conocido(nivel):
    return nivel if nivel in UMBRAL_POR_NIVEL else "Desconocido"


def alertas_de_colas(colas, filas, cola_a_bot=COLA_A_BOT):
    """Devuelve (alertas ordenadas por prioridad, dead-letters con mensajes bajo su umbral)."""
    bots = datos_por_bot(filas)
    alertas = []
    bajo_umbral = []
    for cola in colas:
        bot = bots.get(cola_a_bot.get(cola["nombre"]))
        nivel = nivel_conocido(bot["nivel"]) if bot else "Desconocido"
        fila = {
            "nivel": nivel,
            "bot": bot["etiqueta"] if bot else "(bot desconocido)",
            "cola": cola["nombre"],
            "mensajes": cola["listos"],
            "edad": cola["edad"],
            "tasa": bot["tasa"] if bot else None,
            "no_lo_refleja": False,
        }

        if es_dead_letter(cola):
            umbral = UMBRAL_POR_NIVEL.get(nivel, 0)
            fila["umbral"] = umbral
            if cola["listos"] > umbral:
                fila["problema"] = f"dead-letter > {umbral}"
                tasa = fila["tasa"]
                fila["no_lo_refleja"] = tasa is not None and tasa >= TASA_QUE_NO_REFLEJA
                alertas.append(fila)
            elif cola["listos"] > 0:
                bajo_umbral.append(fila)
        elif cola["listos"] > 0 and cola["consumidores"] == 0:
            fila["problema"] = "sin consumidores"
            alertas.append(fila)

    # Primero por nivel de servicio y, dentro de cada nivel, por cantidad de mensajes.
    alertas.sort(key=lambda f: (ORDEN_DE_NIVELES.index(f["nivel"]), -f["mensajes"]))
    return alertas, bajo_umbral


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


def resumen_anexo_b(lineas):
    filas = leer_tablero(lineas)
    salida = ["ANEXO B - TABLERO DE EJECUCIONES", ""]

    subidas, sin_datos = subidas_de_duracion(filas)
    salida.append(f"3. Bots cuya duracion subio mas de {AUMENTO_MAXIMO}%: {len(subidas)}")
    for bot, promedio, ultimo, aumento in subidas:
        salida.append(
            f"   {bot}: de {promedio:.1f} a {ultimo['duracion']:.1f} min "
            f"el {ultimo['fecha']:%Y-%m-%d} (+{aumento:.0f}%)"
        )
    if sin_datos:
        salida.append(f"   Sin dias suficientes para comparar: {', '.join(sin_datos)}")

    fallas = dias_con_fallas(filas)
    salida += ["", f"4. Dias con tasa de exito menor a 100%: {len(fallas)}"]
    for fila in fallas:
        tasa = "sin dato" if fila["tasa"] is None else f"{fila['tasa']:g}%"
        salida.append(f"   {fila['fecha']:%Y-%m-%d} {fila['bot']}: {tasa}")
    return "\n".join(salida)


def resumen_anexo_c(lineas):
    colas = leer_colas(lineas)
    salida = ["ANEXO C - ESTADO DE COLAS", ""]

    sin_consumidor = colas_sin_consumidor(colas)
    salida.append(f"5. Colas de trabajo con mensajes esperando y ningun consumidor: {len(sin_consumidor)}")
    for cola in sin_consumidor:
        salida.append(f"   {cola['nombre']}: {cola['listos']} mensajes listos, mas antiguo: {cola['edad']}")

    llenas = dead_letter_llenas(colas)
    salida += ["", f"   Colas dead-letter con mas de {MAXIMO_DEAD_LETTER} mensajes: {len(llenas)}"]
    for cola in llenas:
        salida.append(f"   {cola['nombre']}: {cola['listos']} mensajes, mas antiguo: {cola['edad']}")
    return "\n".join(salida)


def resumen_alerta(lineas_tablero, lineas_colas, cola_a_bot=COLA_A_BOT):
    colas = leer_colas(lineas_colas)
    alertas, bajo_umbral = alertas_de_colas(colas, leer_tablero(lineas_tablero), cola_a_bot)
    salida = [
        "MEJORA - ALERTA DE COLAS POR PRIORIDAD (cruza el tablero con el estado de colas)",
        "",
        f"6. Alertas: {len(alertas)}",
    ]

    titulos = ["Nivel", "Bot (cliente)", "Cola", "Problema", "Mensajes", "Mas antiguo", "Tasa ultimo dia"]
    filas = []
    for f in alertas:
        tasa = "sin dato" if f["tasa"] is None else f"{f['tasa']:g}%"
        if f["no_lo_refleja"]:
            tasa += "  <- la tasa no lo refleja"
        filas.append([f["nivel"], f["bot"], f["cola"], f["problema"], str(f["mensajes"]), f["edad"], tasa])

    if filas:
        # Ancho de cada columna: el del texto mas largo, para que la tabla quede alineada.
        anchos = [max(len(fila[i]) for fila in [titulos] + filas) for i in range(len(titulos))]
        for fila in [titulos] + filas:
            salida.append("   " + "  ".join(texto.ljust(ancho) for texto, ancho in zip(fila, anchos)).rstrip())

    for f in bajo_umbral:
        salida.append(
            f"   Sin alerta: {f['cola']} ({f['nivel']}, {f['mensajes']} mensajes, umbral {f['umbral']})"
        )
    return "\n".join(salida)


def main():
    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else CARPETA_POR_DEFECTO
    codigo = 0
    for letra, resumir in [("A", resumen_anexo_a), ("B", resumen_anexo_b), ("C", resumen_anexo_c)]:
        try:
            print(resumir(leer_lineas(buscar_anexo(carpeta, letra))))
            print()
        except (OSError, ValueError) as error:
            print(f"ERROR: {error}", file=sys.stderr)
            codigo = 1

    # La mejora necesita dos archivos a la vez: el tablero (B) y el estado de colas (C).
    try:
        tablero = leer_lineas(buscar_anexo(carpeta, "B"))
        colas = leer_lineas(buscar_anexo(carpeta, "C"))
        print(resumen_alerta(tablero, colas))
    except (OSError, ValueError) as error:
        print(f"ERROR en la alerta de colas: {error}", file=sys.stderr)
        codigo = 1
    return codigo


if __name__ == "__main__":
    sys.exit(main())
