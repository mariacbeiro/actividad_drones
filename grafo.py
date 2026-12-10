
"""
Construcción del grafo dirigido y ponderado utilizado
en la planificación multiobjetivo de rutas de drones.

Cada arista contiene tres pesos:
    - Distancia.
    - Riesgo.
    - Consumo de batería.

Solo se crean aristas que respetan las zonas no-fly.
"""

import math

from collections import deque

from geometria import (
    distancia,
    segmento_seguro,
    distancia_segmento_poligono
)


# ============================================================
# 1. CONSTRUCCIÓN DE LOS NODOS
# ============================================================

def construir_nodos(instancia):
    """
    Agrupa el hub, los destinos y las estaciones de
    recarga en un único diccionario de nodos.
    """

    nodos = {}

    # Añadimos el hub central.
    hub = instancia["hub"]

    nodos[hub["id"]] = {
        "coordenadas": tuple(hub["coordenadas"]),
        "tipo": "hub"
    }

    # Añadimos los destinos de entrega.
    for destino in instancia["destinos"]:

        nodos[destino["id"]] = {
            "coordenadas": tuple(destino["coordenadas"]),
            "tipo": "destino"
        }

    # Añadimos las estaciones de recarga.
    for estacion in instancia["estaciones_recarga"]:

        nodos[estacion["id"]] = {
            "coordenadas": tuple(estacion["coordenadas"]),
            "tipo": "recarga"
        }

    return nodos


# ============================================================
# 2. CÁLCULO DEL RIESGO
# ============================================================

def calcular_riesgo(a, b, poligonos):
    """
    Calcula el riesgo de un desplazamiento válido.

    El riesgo aumenta con la distancia recorrida y
    disminuye al alejarse de las zonas prohibidas.
    """

    distancia_tramo = distancia(a, b)

    # Si no existen zonas prohibidas, el riesgo es cero.
    if not poligonos:
        return 0.0

    # Buscamos la zona prohibida más cercana al segmento.
    separacion_minima = min(
        distancia_segmento_poligono(a, b, poligono)
        for poligono in poligonos
    )

    # Aplicamos la fórmula de riesgo definida
    # para nuestra simulación.
    riesgo = distancia_tramo / (1.0 + separacion_minima)

    return riesgo


# ============================================================
# 3. CÁLCULO DEL CONSUMO ENERGÉTICO
# ============================================================

def calcular_consumo(distancia_tramo, bateria):
    """
    Calcula el consumo de batería de un desplazamiento
    teniendo en cuenta la distancia y el factor de viento.
    """

    consumo = (
        distancia_tramo
        * bateria["consumo_por_km"]
        * bateria["factor_viento"]
    )

    return consumo


# ============================================================
# 4. CONSTRUCCIÓN DEL GRAFO
# ============================================================

def construir_grafo(instancia):
    """
    Construye un grafo dirigido mediante listas
    de adyacencia representadas con diccionarios.

    Cada arista almacena distancia, riesgo y consumo.
    """

    nodos = construir_nodos(instancia)

    poligonos = [
        zona["vertices"]
        for zona in instancia["zonas_no_fly"]
    ]

    bateria = instancia["bateria"]

    # Inicializamos una lista de vecinos vacía
    # para cada nodo.
    grafo = {
        identificador: {}
        for identificador in nodos
    }

    # Comprobamos todas las parejas ordenadas de nodos.
    for origen in nodos:

        for destino in nodos:

            # No creamos aristas de un nodo hacia sí mismo.
            if origen == destino:
                continue

            a = nodos[origen]["coordenadas"]
            b = nodos[destino]["coordenadas"]

            # Descartamos cualquier segmento que atraviese
            # o toque una zona de vuelo prohibido.
            if not segmento_seguro(a, b, poligonos):
                continue

            # Calculamos los tres pesos de la arista.
            distancia_tramo = distancia(a, b)

            riesgo = calcular_riesgo(
                a, b, poligonos
            )

            consumo = calcular_consumo(
                distancia_tramo, bateria
            )

            # Almacenamos la arista dirigida.
            grafo[origen][destino] = {
                "distancia": distancia_tramo,
                "riesgo": riesgo,
                "consumo": consumo
            }

    return grafo


# ============================================================
# 5. BÚSQUEDA EN ANCHURA (BFS)
# ============================================================

def obtener_alcanzables(grafo, origen):
    """
    Obtiene todos los nodos alcanzables desde un
    nodo inicial mediante búsqueda en anchura (BFS).

    Esta comprobación solo analiza la conectividad,
    sin tener en cuenta el consumo de batería.
    """

    visitados = {origen}

    # La cola almacena los nodos pendientes de explorar.
    cola = deque([origen])

    while cola:

        # Extraemos el primer nodo de la cola.
        actual = cola.popleft()

        # Recorremos todos sus vecinos.
        for vecino in grafo[actual]:

            if vecino not in visitados:

                visitados.add(vecino)

                cola.append(vecino)

    return visitados


# ============================================================
# 6. INVERSIÓN DEL GRAFO
# ============================================================

def invertir_grafo(grafo):
    """
    Invierte el sentido de todas las aristas.

    Permite comprobar si los nodos pueden regresar
    al hub, además de ser alcanzables desde él.
    """

    invertido = {
        nodo: {}
        for nodo in grafo
    }

    for origen in grafo:

        for destino, pesos in grafo[origen].items():

            invertido[destino][origen] = pesos.copy()

    return invertido


# ============================================================
# 7. VALIDACIÓN DE LA CONECTIVIDAD
# ============================================================

def comprobar_conectividad(grafo, hub="HUB"):
    """
    Comprueba si todos los nodos son alcanzables
    desde el hub y pueden regresar a él.
    """

    alcanzables_ida = obtener_alcanzables(
        grafo, hub
    )

    alcanzables_vuelta = obtener_alcanzables(
        invertir_grafo(grafo), hub
    )

    todos_los_nodos = set(grafo)

    # Identificamos los nodos que presentan problemas.
    sin_ida = todos_los_nodos - alcanzables_ida
    sin_vuelta = todos_los_nodos - alcanzables_vuelta

    return {
        "conectado": not sin_ida and not sin_vuelta,
        "alcanzables": len(alcanzables_ida),
        "sin_ida": sorted(sin_ida),
        "sin_vuelta": sorted(sin_vuelta)
    }


# ============================================================
# 8. ESTADÍSTICAS DEL GRAFO
# ============================================================

def estadisticas_grafo(grafo):
    """
    Calcula el número de nodos, aristas y densidad
    del grafo dirigido.
    """

    numero_nodos = len(grafo)

    numero_aristas = sum(
        len(vecinos)
        for vecinos in grafo.values()
    )

    # Número máximo de aristas dirigidas posibles
    # sin contar conexiones de un nodo consigo mismo.
    maximo_aristas = numero_nodos * (numero_nodos - 1)

    densidad = (
        numero_aristas / maximo_aristas
        if maximo_aristas > 0
        else 0.0
    )

    return {
        "nodos": numero_nodos,
        "aristas_validas": numero_aristas,
        "aristas_descartadas": (
            maximo_aristas - numero_aristas
        ),
        "densidad": densidad
    }
