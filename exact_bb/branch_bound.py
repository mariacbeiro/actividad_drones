
"""
Algoritmo exacto Branch and Bound multiobjetivo.

Utiliza búsqueda en profundidad y cotas inferiores
para obtener una frontera de Pareto de rutas factibles.

Objetivos:
    - Minimizar la distancia total.
    - Minimizar el riesgo acumulado.
    - Minimizar el número de recargas.

Si se alcanza el límite temporal, devuelve la frontera
aproximada obtenida hasta ese momento.
"""

import math
import time

from grafo import construir_grafo

from pareto import (
    actualizar_frontera,
    cota_dominada
)

from validar_datasets import validar_ruta


# ============================================================
# 1. CONFIGURACIÓN
# ============================================================

# Tolerancia para las operaciones con batería.
EPSILON = 1e-9

# Límite temporal inicial para cada ejecución.
TIEMPO_MAXIMO = 10.0



# ============================================================
# 2. CÁLCULO DE LOS COSTES MÍNIMOS DE ENTRADA Y SALIDA
# ============================================================

def calcular_minimos_entrada(grafo):
    """
    Calcula los costes mínimos de entrada y salida
    de cada nodo del grafo.

    Estos valores permiten obtener cotas inferiores
    más ajustadas para la distancia y el riesgo.

    Conservamos el nombre original de la función
    para no modificar su llamada desde resolver().
    """

    minimos = {
        nodo: {
            "distancia": math.inf,
            "riesgo": math.inf,
            "distancia_salida": math.inf,
            "riesgo_salida": math.inf
        }
        for nodo in grafo
    }

    # Recorremos todas las aristas válidas del grafo.
    for origen, vecinos in grafo.items():

        for destino, pesos in vecinos.items():

            # Costes mínimos de entrada al destino.
            minimos[destino]["distancia"] = min(
                minimos[destino]["distancia"],
                pesos["distancia"]
            )

            minimos[destino]["riesgo"] = min(
                minimos[destino]["riesgo"],
                pesos["riesgo"]
            )

            # Costes mínimos de salida desde el origen.
            minimos[origen]["distancia_salida"] = min(
                minimos[origen]["distancia_salida"],
                pesos["distancia"]
            )

            minimos[origen]["riesgo_salida"] = min(
                minimos[origen]["riesgo_salida"],
                pesos["riesgo"]
            )

    return minimos



# ============================================================
# 3. CÁLCULO DE LA COTA INFERIOR
# ============================================================

def calcular_cota(
    pendientes,
    hub,
    costes,
    minimos,
    actual
):
    """
    Calcula una cota inferior combinando los costes
    mínimos de entrada y salida.

    Ambas estimaciones son optimistas. Seleccionamos
    la mayor para obtener una cota más ajustada.

    No sumamos ambas estimaciones porque estaríamos
    contabilizando dos veces algunas aristas.
    """

    distancia_actual, riesgo_actual, recargas = costes

    # Todos los destinos pendientes y el hub final
    # necesitan recibir al menos una arista de entrada.
    nodos_entrada = pendientes | {hub}

    # Debemos salir del nodo actual y de todos
    # los destinos que todavía no hemos visitado.
    nodos_salida = pendientes | {actual}

    # Estimación basada en las aristas de entrada.
    distancia_entrada = sum(
        minimos[nodo]["distancia"]
        for nodo in sorted(nodos_entrada)
    )

    riesgo_entrada = sum(
        minimos[nodo]["riesgo"]
        for nodo in sorted(nodos_entrada)
    )

    # Estimación basada en las aristas de salida.
    distancia_salida = sum(
        minimos[nodo]["distancia_salida"]
        for nodo in sorted(nodos_salida)
    )

    riesgo_salida = sum(
        minimos[nodo]["riesgo_salida"]
        for nodo in sorted(nodos_salida)
    )

    # Seleccionamos la mayor de las dos cotas.
    distancia_minima = distancia_actual + max(
        distancia_entrada,
        distancia_salida
    )

    riesgo_minimo = riesgo_actual + max(
        riesgo_entrada,
        riesgo_salida
    )

    # Las recargas realizadas siguen siendo una
    # cota inferior del número final de recargas.
    return (
        distancia_minima,
        riesgo_minimo,
        recargas
    )



# ============================================================
# 4. ALGORITMO BRANCH AND BOUND
# ============================================================

def resolver(
    instancia,
    grafo=None,
    tiempo_maximo=TIEMPO_MAXIMO
):
    """
    Resuelve una instancia mediante Branch and Bound.

    Parámetros:
        instancia: diccionario de datos del problema.
        grafo: grafo previamente construido (opcional).
        tiempo_maximo: límite de búsqueda en segundos.

    Devuelve:
        Diccionario con la frontera de Pareto,
        estado de ejecución y estadísticas de búsqueda.
    """

    # Si no recibimos un grafo, lo construimos.
    if grafo is None:
        grafo = construir_grafo(instancia)

    hub = instancia["hub"]["id"]

    destinos = {
        destino["id"]
        for destino in instancia["destinos"]
    }

    estaciones = {
        estacion["id"]
        for estacion in instancia["estaciones_recarga"]
    }

    capacidad = instancia["bateria"]["capacidad"]
    bateria_inicial = instancia["bateria"]["inicial"]

    # Calculamos una única vez los costes mínimos
    # de entrada de cada nodo.
    minimos = calcular_minimos_entrada(grafo)

    # Almacenará las soluciones completas no dominadas.
    frontera = []

    # Contadores para analizar el comportamiento
    # del algoritmo durante los experimentos.
    estadisticas = {
        "nodos_explorados": 0,
        "podas_geometricas": 0,
        "podas_bateria": 0,
        "podas_ciclos": 0,
        "podas_dominancia": 0,
        "soluciones_evaluadas": 0
    }

    # Registramos el instante inicial de la búsqueda.
    inicio = time.perf_counter()

    # --------------------------------------------------------
    # 4.1. EXPLORACIÓN RECURSIVA
    # --------------------------------------------------------

    def explorar(
        actual,
        pendientes,
        bateria,
        ruta,
        costes,
        estaciones_usadas
    ):
        """
        Explora un estado del árbol de búsqueda.

        Genera movimientos hacia destinos pendientes,
        estaciones de recarga o el hub final.
        """

        # Interrumpimos la búsqueda si se alcanza
        # el límite temporal establecido.
        if tiempo_maximo is not None:

            if (
                time.perf_counter() - inicio
                >= tiempo_maximo
            ):

                raise TimeoutError

        estadisticas["nodos_explorados"] += 1

        # Calculamos la cota inferior teniendo en cuenta
        # también el nodo en el que se encuentra el dron.
        cota = calcular_cota(
            pendientes,
            hub,
            costes,
            minimos,
            actual
        )

        # Si una solución completa conocida mejora
        # la cota, descartamos toda la rama.
        if cota_dominada(cota, frontera):

            estadisticas["podas_dominancia"] += 1

            return

        # ----------------------------------------------------
        # 4.2. COMPROBACIÓN DEL REGRESO AL HUB
        # ----------------------------------------------------

        if not pendientes:

            arista = grafo[actual].get(hub)

            # Solo podemos cerrar la ruta si existe
            # una arista segura y batería suficiente.
            if arista is not None:

                if arista["consumo"] <= bateria + EPSILON:

                    ruta_completa = ruta + [hub]

                    # Validamos la ruta completa antes
                    # de incorporarla a la frontera.
                    solucion = validar_ruta(
                        instancia,
                        grafo,
                        ruta_completa
                    )

                    solucion["ruta"] = ruta_completa

                    estadisticas[
                        "soluciones_evaluadas"
                    ] += 1

                    actualizar_frontera(
                        frontera,
                        solucion
                    )

            # No terminamos aquí necesariamente.
            # Pasar por una estación podría producir
            # una alternativa con menor riesgo.

        # ----------------------------------------------------
        # 4.3. GENERACIÓN DE CANDIDATOS
        # ----------------------------------------------------

        candidatos = []

        # Podemos visitar destinos pendientes
        # o estaciones de recarga.
        posibles = pendientes | estaciones

        for siguiente in sorted(posibles):

            # No permitimos desplazamientos
            # de un nodo hacia sí mismo.
            if siguiente == actual:
                continue

            # Evitamos ciclos de recarga entre
            # dos entregas consecutivas.
            if siguiente in estaciones_usadas:

                estadisticas["podas_ciclos"] += 1

                continue

            # Consultamos si existe una arista segura.
            arista = grafo[actual].get(siguiente)

            if arista is None:

                estadisticas["podas_geometricas"] += 1

                continue

            # Comprobamos la batería disponible.
            if arista["consumo"] > bateria + EPSILON:

                estadisticas["podas_bateria"] += 1

                continue

            candidatos.append(
                (
                    siguiente,
                    arista
                )
            )

        # Exploramos primero los destinos de entrega.
        # Dentro de cada tipo priorizamos la distancia.
        # Esto es una heurística de ordenación:
        # no elimina ninguna alternativa.
        candidatos.sort(
            key=lambda candidato: (
                candidato[0] in estaciones,
                candidato[1]["distancia"],
                candidato[1]["riesgo"],
                candidato[0]
            )
        )

        # ----------------------------------------------------
        # 4.4. RAMIFICACIÓN
        # ----------------------------------------------------

        for siguiente, arista in candidatos:

            # Actualizamos los costes acumulados.
            nueva_distancia = (
                costes[0] + arista["distancia"]
            )

            nuevo_riesgo = (
                costes[1] + arista["riesgo"]
            )

            nuevas_recargas = costes[2]

            # Descontamos la energía del desplazamiento.
            nueva_bateria = max(
                0.0,
                bateria - arista["consumo"]
            )

            # Copiamos los conjuntos para evitar
            # modificar el estado de otras ramas.
            nuevos_pendientes = pendientes.copy()

            nuevas_estaciones = estaciones_usadas.copy()

            if siguiente in estaciones:

                # Recargamos completamente la batería.
                nueva_bateria = capacidad

                nuevas_recargas += 1

                nuevas_estaciones.add(siguiente)

            else:

                # Marcamos el destino como visitado.
                nuevos_pendientes.remove(siguiente)

                # Después de una entrega podemos
                # volver a utilizar las estaciones.
                nuevas_estaciones.clear()

            nuevos_costes = (
                nueva_distancia,
                nuevo_riesgo,
                nuevas_recargas
            )

            # Exploramos recursivamente el nuevo estado.
            explorar(
                siguiente,
                nuevos_pendientes,
                nueva_bateria,
                ruta + [siguiente],
                nuevos_costes,
                nuevas_estaciones
            )

    # ========================================================
    # 5. INICIO DE LA BÚSQUEDA
    # ========================================================

    estado = "COMPLETADO"

    try:

        explorar(
            actual=hub,
            pendientes=destinos,
            bateria=bateria_inicial,
            ruta=[hub],
            costes=(0.0, 0.0, 0),
            estaciones_usadas=set()
        )

    except TimeoutError:

        # Conservamos todas las soluciones encontradas
        # aunque la búsqueda no haya terminado.
        estado = "TIMEOUT"

    tiempo_busqueda = time.perf_counter() - inicio

    # Ordenamos la frontera para facilitar su revisión.
    frontera.sort(
        key=lambda solucion: (
            solucion["distancia_total"],
            solucion["riesgo_total"],
            solucion["numero_recargas"]
        )
    )

    return {
        "algoritmo": "branch_and_bound",
        "estado": estado,
        "busqueda_completa": estado == "COMPLETADO",
        "tiempo_busqueda": tiempo_busqueda,
        "numero_soluciones": len(frontera),
        "frontera": frontera,
        "estadisticas": estadisticas
    }
