
"""
Generador de datasets para la planificación multiobjetivo
de rutas de drones en entornos urbanos.

Genera cuatro instancias reproducibles con 10, 15, 20 y
25 destinos, estaciones de recarga y zonas no-fly.

Los archivos se almacenan en formato JSON para que puedan
ser utilizados por los tres algoritmos de resolución.
"""

import json
import random

from pathlib import Path

from configuracion import (
    ANCHO_MAPA,
    ALTO_MAPA,
    HUB,
    TAMANOS_INSTANCIAS,
    NUM_ESTACIONES,
    NUM_ZONAS_NO_FLY,
    MARGEN_SEGURIDAD,
    CAPACIDAD_BATERIA,
    BATERIA_INICIAL,
    CONSUMO_POR_KM,
    FACTOR_VIENTO,
    SEMILLA_DATOS
)

from geometria import (
    distancia,
    punto_seguro
)


# ============================================================
# 1. CONFIGURACIÓN DEL GENERADOR
# ============================================================

# Ruta absoluta de la carpeta donde se encuentra este archivo.
DIRECTORIO_PROYECTO = Path(__file__).resolve().parent

# Carpeta en la que se almacenarán los archivos JSON.
DIRECTORIO_DATASETS = DIRECTORIO_PROYECTO / "datasets"

# Separación mínima entre destinos, estaciones y hub.
# Está expresada en kilómetros: 0.2 km = 200 metros.
DISTANCIA_MINIMA_PUNTOS = 0.2

# Número máximo de intentos para generar los destinos.
# Evita que el programa entre en un bucle infinito
# si las restricciones impiden generar suficientes puntos.
MAX_INTENTOS = 100000


# ============================================================
# 2. GENERACIÓN DE ZONAS NO-FLY
# ============================================================

def generar_zonas_no_fly():
    """
    Define tres polígonos de formas diferentes.

    Las zonas son iguales en las cuatro instancias para
    facilitar la comparación experimental.

    Devuelve:
        Lista de polígonos con sus identificadores y vértices.
    """

    zonas = [
        {
            "id": "Z1",
            "tipo": "rectangulo",
            "vertices": [
                (2.0, 4.0),
                (3.5, 4.0),
                (3.5, 6.0),
                (2.0, 6.0)
            ]
        },
        {
            "id": "Z2",
            "tipo": "triangulo",
            "vertices": [
                (6.5, 2.0),
                (8.5, 2.0),
                (7.5, 4.0)
            ]
        },
        {
            "id": "Z3",
            "tipo": "pentagono",
            "vertices": [
                (5.5, 8.0),
                (7.0, 7.5),
                (7.5, 8.5),
                (6.5, 9.5),
                (5.0, 9.0)
            ]
        }
    ]

    return zonas


# ============================================================
# 3. GENERACIÓN DE ESTACIONES DE RECARGA
# ============================================================

def generar_estaciones():
    """
    Distribuye cuatro estaciones de recarga por el mapa.

    Las estaciones permanecen en las mismas posiciones
    en todas las instancias.
    """

    estaciones = [
        {"id": "R1", "coordenadas": (1.0, 1.0)},
        {"id": "R2", "coordenadas": (9.0, 1.0)},
        {"id": "R3", "coordenadas": (9.0, 9.0)},
        {"id": "R4", "coordenadas": (1.0, 9.0)}
    ]

    return estaciones


# ============================================================
# 4. COMPROBACIÓN DE LA SEPARACIÓN ENTRE PUNTOS
# ============================================================

def punto_separado(punto, puntos_existentes):
    """
    Comprueba que un nuevo punto mantiene la separación
    mínima respecto a todos los puntos ya existentes.

    Devuelve True si cumple la condición y False si está
    demasiado cerca de algún otro punto.
    """

    for otro_punto in puntos_existentes:

        if distancia(punto, otro_punto) < DISTANCIA_MINIMA_PUNTOS:
            return False

    return True


# ============================================================
# 5. GENERACIÓN DE DESTINOS ALEATORIOS
# ============================================================

def generar_destinos(numero_destinos, zonas, estaciones):
    """
    Genera destinos aleatorios que cumplen las restricciones
    geométricas y de separación mínima.

    Parámetros:
        numero_destinos: cantidad de destinos solicitada.
        zonas: lista de zonas no-fly.
        estaciones: lista de estaciones de recarga.

    Devuelve:
        Lista de destinos válidos con identificador
        y coordenadas.
    """

    # Creamos un generador aleatorio independiente.
    # La semilla garantiza que los resultados sean reproducibles.
    generador = random.Random(SEMILLA_DATOS)

    # Extraemos únicamente los vértices de cada polígono
    # para poder utilizar las funciones de geometria.py.
    poligonos = [
        zona["vertices"] for zona in zonas
    ]

    destinos = []

    # Inicialmente, los puntos existentes son el hub
    # y las cuatro estaciones de recarga.
    puntos_existentes = [HUB]

    for estacion in estaciones:
        puntos_existentes.append(estacion["coordenadas"])

    intentos = 0

    # Generamos puntos hasta alcanzar el número solicitado.
    while len(destinos) < numero_destinos:

        intentos += 1

        # Interrumpimos la generación si se supera el límite
        # de intentos establecido.
        if intentos > MAX_INTENTOS:
            raise RuntimeError(
                "No se han podido generar suficientes destinos."
            )

        # Generamos coordenadas aleatorias dentro del mapa.
        # Dejamos también un margen respecto a sus límites.
        x = generador.uniform(
            MARGEN_SEGURIDAD,
            ANCHO_MAPA - MARGEN_SEGURIDAD
        )

        y = generador.uniform(
            MARGEN_SEGURIDAD,
            ALTO_MAPA - MARGEN_SEGURIDAD
        )

        # Redondeamos a tres decimales.
        # En kilómetros, equivale a una precisión de un metro.
        punto = (round(x, 3), round(y, 3))

        # Descartamos el punto si está dentro de una zona
        # prohibida o demasiado cerca de ella.
        if not punto_seguro(punto, poligonos):
            continue

        # Descartamos el punto si está demasiado cerca
        # de un destino, estación o del hub.
        if not punto_separado(punto, puntos_existentes):
            continue

        # Si supera las comprobaciones, creamos el destino.
        destino = {
            "id": f"D{len(destinos) + 1}",
            "coordenadas": punto
        }

        destinos.append(destino)

        # Añadimos sus coordenadas a los puntos existentes
        # para comprobar los siguientes destinos.
        puntos_existentes.append(punto)

    print(
        f"Destinos generados: {len(destinos)} "
        f"en {intentos} intentos."
    )

    return destinos


# ============================================================
# 6. CONSTRUCCIÓN DE UNA INSTANCIA
# ============================================================

def crear_instancia(numero_destinos, destinos,
                    zonas, estaciones):
    """
    Construye un diccionario con toda la información
    necesaria para representar una instancia del problema.
    """

    instancia = {
        "nombre": f"instancia_{numero_destinos}",

        "numero_destinos": numero_destinos,

        "semilla": SEMILLA_DATOS,

        "mapa": {
            "ancho": ANCHO_MAPA,
            "alto": ALTO_MAPA,
            "unidad": "km"
        },

        "hub": {
            "id": "HUB",
            "coordenadas": HUB
        },

        # Seleccionamos los primeros N destinos.
        # Así las instancias comparten los destinos iniciales.
        "destinos": destinos[:numero_destinos],

        "estaciones_recarga": estaciones,

        "zonas_no_fly": zonas,

        "bateria": {
            "capacidad": CAPACIDAD_BATERIA,
            "inicial": BATERIA_INICIAL,
            "consumo_por_km": CONSUMO_POR_KM,
            "factor_viento": FACTOR_VIENTO
        },

        "restricciones": {
            "margen_seguridad": MARGEN_SEGURIDAD,
            "distancia_minima_puntos": DISTANCIA_MINIMA_PUNTOS
        }
    }

    return instancia


# ============================================================
# 7. VALIDACIÓN BÁSICA DE UNA INSTANCIA
# ============================================================

def validar_instancia(instancia):
    """
    Comprueba que la instancia cumple los requisitos
    básicos antes de guardarla.

    Esta validación comprueba los datos y la ubicación
    de los puntos, pero todavía no demuestra que exista
    una ruta completa factible con la batería disponible.
    """

    destinos = instancia["destinos"]
    estaciones = instancia["estaciones_recarga"]
    zonas = instancia["zonas_no_fly"]

    poligonos = [
        zona["vertices"] for zona in zonas
    ]

    # Comprobamos el número de destinos.
    if len(destinos) != instancia["numero_destinos"]:
        raise ValueError("Número de destinos incorrecto.")

    # Comprobamos el número de estaciones.
    if len(estaciones) != NUM_ESTACIONES:
        raise ValueError("Número de estaciones incorrecto.")

    # Comprobamos el número mínimo de zonas prohibidas.
    if len(zonas) < NUM_ZONAS_NO_FLY:
        raise ValueError("Número insuficiente de zonas no-fly.")

    # Agrupamos todos los puntos del mapa.
    puntos = [instancia["hub"]] + estaciones + destinos

    # Comprobamos que no existan identificadores duplicados.
    identificadores = [punto["id"] for punto in puntos]

    if len(identificadores) != len(set(identificadores)):
        raise ValueError("Existen identificadores duplicados.")

    # Validamos individualmente cada punto.
    for punto in puntos:

        coordenadas = punto["coordenadas"]
        x, y = coordenadas

        # Comprobamos los límites del mapa.
        if not (0 <= x <= ANCHO_MAPA and 0 <= y <= ALTO_MAPA):
            raise ValueError(
                f"El punto {punto['id']} está fuera del mapa."
            )

        # Comprobamos que no esté dentro ni demasiado cerca
        # de ninguna zona prohibida.
        if not punto_seguro(coordenadas, poligonos):
            raise ValueError(
                f"El punto {punto['id']} no es seguro."
            )

    # Comprobamos la separación entre todos los pares
    # de puntos del mapa.
    for i in range(len(puntos)):

        for j in range(i + 1, len(puntos)):

            punto_a = puntos[i]
            punto_b = puntos[j]

            separacion = distancia(
                punto_a["coordenadas"],
                punto_b["coordenadas"]
            )

            if separacion < DISTANCIA_MINIMA_PUNTOS:
                raise ValueError(
                    f"Los puntos {punto_a['id']} y "
                    f"{punto_b['id']} están demasiado cerca."
                )

    return True


# ============================================================
# 8. ALMACENAMIENTO EN FORMATO JSON
# ============================================================

def guardar_instancia(instancia):
    """
    Guarda una instancia en un archivo JSON.

    El parámetro indent permite que el archivo sea legible
    y pueda revisarse manualmente desde Visual Studio Code.
    """

    # Creamos la carpeta si todavía no existe.
    DIRECTORIO_DATASETS.mkdir(
        parents=True,
        exist_ok=True
    )

    nombre_archivo = f"{instancia['nombre']}.json"

    ruta_archivo = DIRECTORIO_DATASETS / nombre_archivo

    # Abrimos el archivo en modo escritura.
    # Si ya existe, se sobrescribe con los mismos datos
    # mientras no se modifiquen los parámetros o la semilla.
    with open(ruta_archivo, "w", encoding="utf-8") as archivo:

        json.dump(
            instancia,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    return ruta_archivo


# ============================================================
# 9. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """
    Genera, valida y guarda las cuatro instancias
    obligatorias del proyecto.
    """

    print("GENERACIÓN DE DATASETS")
    print("=" * 50)

    # Generamos los elementos comunes a las cuatro instancias.
    zonas = generar_zonas_no_fly()
    estaciones = generar_estaciones()

    # Generamos una única lista con el número máximo
    # de destinos necesario: 25.
    destinos = generar_destinos(
        max(TAMANOS_INSTANCIAS),
        zonas,
        estaciones
    )

    print("-" * 50)

    # Construimos una instancia para cada tamaño solicitado.
    for numero_destinos in TAMANOS_INSTANCIAS:

        instancia = crear_instancia(
            numero_destinos,
            destinos,
            zonas,
            estaciones
        )

        # Validamos la instancia antes de guardarla.
        validar_instancia(instancia)

        ruta = guardar_instancia(instancia)

        print(f"Archivo: {ruta.name}")
        print(f"  Destinos: {len(instancia['destinos'])}")
        print(f"  Estaciones: {len(estaciones)}")
        print(f"  Zonas no-fly: {len(zonas)}")
        print("  Validación básica: CORRECTA")
        print("-" * 50)

    print("Todos los datasets se han generado correctamente.")


# Ejecutamos el programa únicamente cuando este archivo
# se lanza directamente desde la terminal.
if __name__ == "__main__":
    main()
