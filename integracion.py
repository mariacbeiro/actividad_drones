
import math
import time

from grafo import construir_grafo
from validar_datasets import validar_ruta
from pareto import domina, obtener_objetivos

from exact_bb.branch_bound import (
    resolver as resolver_exacto
)

from geo_heuristic.heuristica import (
    resolver as resolver_geometrico
)

from metaheuristic.recocido_simulado import (
    resolver as resolver_metaheuristico
)


# ============================================================
# 1. CONFIGURACIÓN COMÚN
# ============================================================

ALGORITMOS = (
    "exact_bb",
    "geo_heuristic",
    "metaheuristic"
)

TIEMPO_MAXIMO_BB = 10
ANCHO_HAZ = 10
SEMILLA = 42
ITERACIONES_MAXIMAS = 1500

# Tolerancia para comparar números decimales.
EPSILON = 1e-9


# ============================================================
# 2. VALIDACIÓN DE UNA SOLUCIÓN
# ============================================================

def validar_solucion(instancia, grafo, solucion):
    """
    Comprueba nuevamente una solución devuelta
    por cualquiera de los tres algoritmos.

    Recalcula sus objetivos y verifica que coinciden
    con los valores almacenados.
    """

    ruta = solucion["ruta"]

    # Reutilizamos el validador general, que comprueba:
    # - Hub inicial y final.
    # - Visita única a todos los destinos.
    # - Intersecciones con zonas prohibidas.
    # - Disponibilidad de batería.
    # - Paradas de recarga.
    try:

        comprobacion = validar_ruta(
            instancia,
            grafo,
            ruta
        )

    except ValueError as error:

        raise ValueError(
            f"Ruta inválida: {error}"
        ) from error

    if not comprobacion["valida"]:

        raise ValueError(
            "La solución no supera la validación."
        )

    if not solucion["valida"]:

        raise ValueError(
            "La solución está marcada como inválida."
        )

    # Comparamos los valores decimales recalculados
    # con los proporcionados por el algoritmo.
    campos_decimales = (
        "distancia_total",
        "riesgo_total",
        "consumo_total",
        "bateria_final"
    )

    for campo in campos_decimales:

        if not math.isclose(
            solucion[campo],
            comprobacion[campo],
            rel_tol=EPSILON,
            abs_tol=EPSILON
        ):

            raise ValueError(
                f"Valor incorrecto en {campo}."
            )

    # Los valores enteros deben coincidir exactamente.
    campos_enteros = (
        "numero_recargas",
        "destinos_visitados"
    )

    for campo in campos_enteros:

        if solucion[campo] != comprobacion[campo]:

            raise ValueError(
                f"Valor incorrecto en {campo}."
            )

    # Comprobamos también el historial de batería.
    historial_original = solucion["historial_bateria"]

    historial_recalculado = (
        comprobacion["historial_bateria"]
    )

    if len(historial_original) != len(
        historial_recalculado
    ):

        raise ValueError(
            "Longitud incorrecta del historial de batería."
        )

    for original, recalculado in zip(
        historial_original,
        historial_recalculado
    ):

        if not math.isclose(
            original,
            recalculado,
            rel_tol=EPSILON,
            abs_tol=EPSILON
        ):

            raise ValueError(
                "Historial de batería incorrecto."
            )

    return True


# ============================================================
# 3. VALIDACIÓN DE LA FRONTERA DE PARETO
# ============================================================

def validar_frontera(instancia, grafo, resultado):
    """
    Comprueba todas las soluciones de la frontera
    y verifica que ninguna domina a otra.
    """

    frontera = resultado["frontera"]

    # El número de soluciones declarado debe coincidir
    # con el número real de soluciones almacenadas.
    if resultado["numero_soluciones"] != len(frontera):

        raise ValueError(
            "Número de soluciones incorrecto."
        )

    # Comprobamos la coherencia del estado.
    if resultado["estado"] == "SIN_SOLUCION" and frontera:

        raise ValueError(
            "Estado incompatible con la frontera."
        )

    # Validamos individualmente todas las rutas.
    for solucion in frontera:

        validar_solucion(
            instancia,
            grafo,
            solucion
        )

    # Comparamos todas las parejas de soluciones.
    for i, solucion_a in enumerate(frontera):

        for j, solucion_b in enumerate(frontera):

            # Una solución no se compara consigo misma.
            if i == j:

                continue

            # Ninguna solución de la frontera puede
            # estar dominada por otra.
            # Extraemos los tres objetivos numéricos antes
            # de comprobar la dominancia entre soluciones.
            if domina(
                obtener_objetivos(solucion_a),
                obtener_objetivos(solucion_b)
            ):

                raise ValueError(
                    f"La solución {i + 1} domina "
                    f"a la solución {j + 1}."
                )

    return {
        "validacion_correcta": True,
        "soluciones_validadas": len(frontera),
        "frontera_no_dominada": True,
        "contiene_soluciones": bool(frontera)
    }


# ============================================================
# 4. EJECUCIÓN DE UN ALGORITMO
# ============================================================

def ejecutar_algoritmo(
    algoritmo,
    instancia,
    grafo,
    tiempo_maximo=TIEMPO_MAXIMO_BB,
    ancho_haz=ANCHO_HAZ,
    semilla=SEMILLA,
    iteraciones=ITERACIONES_MAXIMAS
):
    """
    Ejecuta uno de los tres algoritmos mediante
    una interfaz común.

    Mantiene los parámetros propios de cada método.
    """

    if algoritmo not in ALGORITMOS:

        raise ValueError(
            f"Algoritmo desconocido: {algoritmo}"
        )

    # Medimos la llamada completa al algoritmo.
    # No incluimos la construcción del grafo,
    # puesto que es común a los tres métodos.
    inicio = time.perf_counter()

    if algoritmo == "exact_bb":

        resultado = resolver_exacto(
            instancia,
            grafo,
            tiempo_maximo=tiempo_maximo
        )

    elif algoritmo == "geo_heuristic":

        resultado = resolver_geometrico(
            instancia,
            grafo,
            ancho_haz=ancho_haz
        )

    else:

        resultado = resolver_metaheuristico(
            instancia,
            grafo,
            semilla=semilla,
            iteraciones_maximas=iteraciones
        )

    # Tiempo completo del algoritmo, incluyendo
    # sus operaciones internas de preparación.
    resultado["tiempo_ejecucion"] = (
        time.perf_counter() - inicio
    )

    # Validamos los resultados fuera de la medición
    # temporal para no alterar la comparación.
    resultado["validacion"] = validar_frontera(
        instancia,
        grafo,
        resultado
    )

    return resultado


# ============================================================
# 5. EJECUCIÓN CONJUNTA
# ============================================================

def ejecutar_instancia(
    instancia,
    algoritmo="todos",
    tiempo_maximo=TIEMPO_MAXIMO_BB,
    ancho_haz=ANCHO_HAZ,
    semilla=SEMILLA,
    iteraciones=ITERACIONES_MAXIMAS
):
    """
    Construye el grafo y ejecuta los algoritmos
    seleccionados sobre la misma instancia.
    """

    if algoritmo != "todos" and algoritmo not in ALGORITMOS:

        raise ValueError(
            f"Algoritmo desconocido: {algoritmo}"
        )

    if tiempo_maximo <= 0:

        raise ValueError(
            "El tiempo máximo debe ser positivo."
        )

    if ancho_haz < 1 or iteraciones < 1:

        raise ValueError(
            "El ancho y las iteraciones deben ser positivos."
        )

    # Construimos el grafo una única vez.
    inicio = time.perf_counter()

    grafo = construir_grafo(instancia)

    tiempo_grafo = time.perf_counter() - inicio

    # Seleccionamos los algoritmos que se ejecutarán.
    seleccionados = (
        ALGORITMOS
        if algoritmo == "todos"
        else (algoritmo,)
    )

    resultados = {}

    for nombre in seleccionados:

        resultados[nombre] = ejecutar_algoritmo(
            nombre,
            instancia,
            grafo,
            tiempo_maximo=tiempo_maximo,
            ancho_haz=ancho_haz,
            semilla=semilla,
            iteraciones=iteraciones
        )

    # Devolvemos todos los resultados en una
    # estructura común, preparada para guardar en JSON.
    return {
        "numero_destinos": len(instancia["destinos"]),
        "numero_zonas_no_fly": len(
            instancia["zonas_no_fly"]
        ),
        "numero_nodos": len(grafo),
        "numero_aristas": sum(
            len(vecinos)
            for vecinos in grafo.values()
        ),
        "tiempo_construccion_grafo": tiempo_grafo,
        "parametros": {
            "tiempo_maximo_bb": tiempo_maximo,
            "ancho_haz": ancho_haz,
            "semilla": semilla,
            "iteraciones_maximas": iteraciones
        },
        "resultados": resultados
    }
