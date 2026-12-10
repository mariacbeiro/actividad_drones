
"""
Funciones comunes para gestionar la frontera de Pareto.

Los tres objetivos que se minimizan son:
    1. Distancia total.
    2. Riesgo acumulado.
    3. Número de recargas.

Estas funciones serán compartidas por los tres algoritmos.
"""


# ============================================================
# 1. EXTRACCIÓN DE LOS OBJETIVOS
# ============================================================

def obtener_objetivos(solucion):
    """
    Devuelve los tres objetivos de una solución
    en forma de tupla.
    """

    return (
        solucion["distancia_total"],
        solucion["riesgo_total"],
        solucion["numero_recargas"]
    )


# ============================================================
# 2. DOMINANCIA DE PARETO
# ============================================================

def domina(a, b):
    """
    Comprueba si el vector de objetivos a domina a b.

    Una solución domina a otra cuando:
        - No es peor en ningún objetivo.
        - Es estrictamente mejor en al menos uno.

    Todos los objetivos se minimizan.
    """

    no_es_peor = all(
        x <= y for x, y in zip(a, b)
    )

    es_mejor_en_alguno = any(
        x < y for x, y in zip(a, b)
    )

    return no_es_peor and es_mejor_en_alguno


# ============================================================
# 3. COMPROBACIÓN DE COTAS INFERIORES
# ============================================================

def cota_dominada(cota, frontera):
    """
    Comprueba si una solución completa conocida
    es igual o mejor que una cota inferior.

    En ese caso no necesitamos explorar la rama,
    porque no aportará un nuevo vector no dominado.
    """

    for solucion in frontera:

        objetivos = obtener_objetivos(solucion)

        if all(
            x <= y for x, y in zip(objetivos, cota)
        ):

            return True

    return False


# ============================================================
# 4. ACTUALIZACIÓN DE LA FRONTERA
# ============================================================

def actualizar_frontera(frontera, nueva_solucion):
    """
    Incorpora una solución a la frontera de Pareto
    si no está dominada por otra solución.

    También elimina las soluciones anteriores que
    estén dominadas por la nueva.

    Devuelve True si la solución se ha incorporado.
    """

    nuevos_objetivos = obtener_objetivos(
        nueva_solucion
    )

    # Comprobamos si la nueva solución está dominada
    # o tiene los mismos objetivos que otra existente.
    for solucion in frontera:

        objetivos = obtener_objetivos(solucion)

        if (
            domina(objetivos, nuevos_objetivos)
            or objetivos == nuevos_objetivos
        ):

            return False

    # Eliminamos las soluciones que quedan dominadas
    # por la nueva solución.
    frontera[:] = [
        solucion
        for solucion in frontera
        if not domina(
            nuevos_objetivos,
            obtener_objetivos(solucion)
        )
    ]

    # Incorporamos la nueva solución no dominada.
    frontera.append(nueva_solucion)

    return True
