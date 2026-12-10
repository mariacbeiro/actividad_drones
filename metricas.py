
"""
Métricas de calidad de las fronteras de Pareto.

Incluye:
    - Normalización de objetivos.
    - Hipervolumen dominado tridimensional.
    - Diversidad mediante distancia euclídea media.

Todos los objetivos se consideran de minimización.
"""

import math

from itertools import combinations
from statistics import mean

from pareto import obtener_objetivos


PUNTO_REFERENCIA = (1.1, 1.1, 1.1)


# ============================================================
# 1. LÍMITES COMUNES DE NORMALIZACIÓN
# ============================================================

def calcular_limites(fronteras):
    """
    Calcula los valores mínimos y máximos de cada objetivo.

    Recibe todas las fronteras de los algoritmos y réplicas
    correspondientes a una misma instancia.
    """

    objetivos = [
        obtener_objetivos(solucion)
        for frontera in fronteras
        for solucion in frontera
    ]

    # No podemos calcular límites sin soluciones.
    if not objetivos:
        raise ValueError(
            "No existen soluciones para normalizar."
        )

    # Calculamos los extremos de los tres objetivos.
    minimos = tuple(
        min(vector[i] for vector in objetivos)
        for i in range(3)
    )

    maximos = tuple(
        max(vector[i] for vector in objetivos)
        for i in range(3)
    )

    return minimos, maximos


# ============================================================
# 2. NORMALIZACIÓN DE OBJETIVOS
# ============================================================

def normalizar_objetivos(objetivos, minimos, maximos):
    """
    Normaliza los tres objetivos mediante min-max.

    Si todos los valores de un objetivo son iguales,
    se asigna cero para evitar divisiones entre cero.
    """

    normalizados = []

    for valor, minimo, maximo in zip(
        objetivos,
        minimos,
        maximos
    ):

        rango = maximo - minimo

        if rango == 0:
            normalizados.append(0.0)

        else:
            normalizados.append(
                (valor - minimo) / rango
            )

    return tuple(normalizados)


def normalizar_frontera(frontera, minimos, maximos):
    """
    Transforma una frontera de soluciones en una lista
    de vectores de objetivos normalizados.
    """

    return [
        normalizar_objetivos(
            obtener_objetivos(solucion),
            minimos,
            maximos
        )
        for solucion in frontera
    ]


# ============================================================
# 3. ÁREA DOMINADA EN DOS DIMENSIONES
# ============================================================

def calcular_area_dominada(puntos, referencia):
    """
    Calcula la unión de las áreas dominadas en 2D.

    Utiliza un barrido ordenado para evitar contabilizar
    varias veces las regiones solapadas.
    """

    referencia_x, referencia_y = referencia

    # Conservamos únicamente los puntos que pueden
    # aportar área respecto al punto de referencia.
    puntos_validos = sorted(
        (x, y)
        for x, y in puntos
        if x < referencia_x and y < referencia_y
    )

    area = 0.0

    # Inicialmente no existe ninguna región cubierta.
    limite_y = referencia_y

    for x, y in puntos_validos:

        # Solo añadimos área si el nuevo punto mejora
        # el límite vertical alcanzado anteriormente.
        if y < limite_y:

            anchura = referencia_x - x
            altura = limite_y - y

            area += anchura * altura

            limite_y = y

    return area


# ============================================================
# 4. HIPERVOLUMEN DOMINADO EN TRES DIMENSIONES
# ============================================================

def calcular_hipervolumen(
    puntos,
    referencia=PUNTO_REFERENCIA
):
    """
    Calcula el hipervolumen exacto en tres dimensiones.

    Divide el espacio en franjas del primer objetivo
    y calcula el área dominada en las otras dimensiones.
    """

    referencia_x, referencia_y, referencia_z = referencia

    # Eliminamos duplicados y puntos que no aportan volumen.
    puntos_validos = sorted({
        (x, y, z)
        for x, y, z in puntos
        if (
            x < referencia_x
            and y < referencia_y
            and z < referencia_z
        )
    })

    if not puntos_validos:
        return 0.0

    # Obtenemos los límites de las franjas verticales.
    cortes = sorted({
        punto[0]
        for punto in puntos_validos
    } | {referencia_x})

    volumen = 0.0

    # Recorremos cada franja del primer objetivo.
    for izquierda, derecha in zip(
        cortes,
        cortes[1:]
    ):

        anchura = derecha - izquierda

        # Proyectamos los puntos que dominan
        # la franja sobre las dimensiones Y y Z.
        proyeccion = [
            (y, z)
            for x, y, z in puntos_validos
            if x <= izquierda
        ]

        # Calculamos la unión de las áreas proyectadas.
        area = calcular_area_dominada(
            proyeccion,
            (referencia_y, referencia_z)
        )

        # El volumen de cada franja es área por anchura.
        volumen += anchura * area

    return volumen


# ============================================================
# 5. DIVERSIDAD DE LA FRONTERA
# ============================================================

def calcular_diversidad(puntos):
    """
    Calcula la distancia euclídea media entre todas
    las parejas de vectores de objetivos distintos.
    """

    # Eliminamos posibles vectores duplicados.
    puntos = sorted(set(puntos))

    # Con menos de dos soluciones no existe dispersión.
    if len(puntos) < 2:
        return 0.0

    # combinations genera cada pareja una sola vez.
    distancias = [
        math.dist(punto_a, punto_b)
        for punto_a, punto_b in combinations(puntos, 2)
    ]

    return mean(distancias)


# ============================================================
# 6. EVALUACIÓN COMPLETA DE UNA FRONTERA
# ============================================================

def evaluar_frontera(frontera, minimos, maximos):
    """
    Calcula las métricas de calidad de una frontera.

    Los límites deben ser comunes para todos los
    algoritmos y réplicas de una misma instancia.
    """

    puntos = normalizar_frontera(
        frontera,
        minimos,
        maximos
    )

    hipervolumen = calcular_hipervolumen(puntos)

    # Calculamos el máximo volumen posible dentro
    # del espacio normalizado de referencia.
    volumen_maximo = math.prod(PUNTO_REFERENCIA)

    return {
        "hipervolumen": hipervolumen,

        # Expresamos también el hipervolumen como
        # una proporción comprendida entre 0 y 1.
        "hipervolumen_normalizado": (
            hipervolumen / volumen_maximo
        ),

        "diversidad": calcular_diversidad(puntos),

        "numero_soluciones": len(frontera),

        "objetivos_normalizados": puntos
    }
