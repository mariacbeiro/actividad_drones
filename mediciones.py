
"""
Funciones para la medición experimental de los
algoritmos de planificación de rutas de drones.

El tiempo y la memoria se miden en ejecuciones
separadas para evitar que tracemalloc distorsione
los tiempos de ejecución.
"""

import gc
import tracemalloc

from statistics import mean, stdev

from integracion import (
    ejecutar_algoritmo,
    TIEMPO_MAXIMO_BB,
    ANCHO_HAZ,
    SEMILLA,
    ITERACIONES_MAXIMAS
)


# ============================================================
# 1. MEDICIÓN DEL TIEMPO
# ============================================================

def medir_tiempo(
    algoritmo,
    instancia,
    grafo,
    tiempo_maximo=TIEMPO_MAXIMO_BB,
    ancho_haz=ANCHO_HAZ,
    semilla=SEMILLA,
    iteraciones=ITERACIONES_MAXIMAS
):
    """
    Ejecuta un algoritmo sin monitorización de memoria.

    Devuelve el resultado completo, incluyendo el tiempo
    de ejecución y la frontera de Pareto obtenida.
    """

    # Liberamos objetos pendientes de recolección
    # antes de comenzar la medición.
    gc.collect()

    # Reutilizamos la integración desarrollada
    # y validada durante la fase anterior.
    resultado = ejecutar_algoritmo(
        algoritmo,
        instancia,
        grafo,
        tiempo_maximo=tiempo_maximo,
        ancho_haz=ancho_haz,
        semilla=semilla,
        iteraciones=iteraciones
    )

    return resultado


# ============================================================
# 2. MEDICIÓN DE LA MEMORIA PICO
# ============================================================

def medir_memoria(
    algoritmo,
    instancia,
    grafo,
    tiempo_maximo=TIEMPO_MAXIMO_BB,
    ancho_haz=ANCHO_HAZ,
    semilla=SEMILLA,
    iteraciones=ITERACIONES_MAXIMAS
):
    """
    Mide el máximo de memoria asignada por Python
    durante una ejecución independiente.

    La memoria se devuelve en bytes y MiB.
    """

    # Limpiamos los objetos pendientes de recolección.
    gc.collect()

    # Iniciamos el seguimiento de memoria.
    tracemalloc.start()

    try:

        # Ejecutamos el mismo algoritmo con los
        # mismos parámetros y la misma semilla.
        resultado = ejecutar_algoritmo(
            algoritmo,
            instancia,
            grafo,
            tiempo_maximo=tiempo_maximo,
            ancho_haz=ancho_haz,
            semilla=semilla,
            iteraciones=iteraciones
        )

        # Recuperamos la memoria actual y la memoria
        # máxima alcanzada durante la ejecución.
        memoria_actual, memoria_pico = (
            tracemalloc.get_traced_memory()
        )

    finally:

        # Detenemos el seguimiento incluso si
        # se produce una excepción.
        tracemalloc.stop()

    # Conservamos también el estado de esta ejecución
    # para detectar posibles diferencias por el timeout.
    return {
        "memoria_actual_bytes": memoria_actual,
        "memoria_pico_bytes": memoria_pico,
        "memoria_pico_mib": memoria_pico / (1024 ** 2),
        "estado_medicion_memoria": resultado["estado"],
        "soluciones_medicion_memoria": (
            resultado["numero_soluciones"]
        )
    }


# ============================================================
# 3. EJECUCIÓN DE UNA RÉPLICA EXPERIMENTAL
# ============================================================

def ejecutar_replica(
    algoritmo,
    instancia,
    grafo,
    replica,
    semilla,
    tiempo_maximo=TIEMPO_MAXIMO_BB,
    ancho_haz=ANCHO_HAZ,
    iteraciones=ITERACIONES_MAXIMAS
):
    """
    Ejecuta una réplica experimental completa.

    Combina la medición temporal y la medición
    independiente de memoria.
    """

    # Primera ejecución: tiempo y calidad.
    resultado = medir_tiempo(
        algoritmo,
        instancia,
        grafo,
        tiempo_maximo=tiempo_maximo,
        ancho_haz=ancho_haz,
        semilla=semilla,
        iteraciones=iteraciones
    )

    # Segunda ejecución: memoria.
    memoria = medir_memoria(
        algoritmo,
        instancia,
        grafo,
        tiempo_maximo=tiempo_maximo,
        ancho_haz=ancho_haz,
        semilla=semilla,
        iteraciones=iteraciones
    )

    # Unificamos los resultados de ambas mediciones.
    resultado.update(memoria)

    # Añadimos los datos identificativos de la réplica.
    resultado["replica"] = replica
    resultado["semilla"] = semilla
    resultado["numero_destinos"] = len(
        instancia["destinos"]
    )

    return resultado


# ============================================================
# 4. RESUMEN ESTADÍSTICO
# ============================================================

def calcular_estadisticas(valores):
    """
    Calcula las principales medidas estadísticas
    de un conjunto de resultados experimentales.
    """

    # No podemos calcular estadísticas sin datos.
    if not valores:
        raise ValueError(
            "No existen valores para analizar."
        )

    return {
        "media": mean(valores),
        "minimo": min(valores),
        "maximo": max(valores),

        # La desviación estándar muestral requiere
        # al menos dos observaciones.
        "desviacion_estandar": (
            stdev(valores)
            if len(valores) > 1
            else 0.0
        ),

        "numero_mediciones": len(valores)
    }
