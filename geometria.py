
"""
Funciones de geometría computacional para la planificación
multiobjetivo de rutas de drones.

Permite calcular distancias, detectar intersecciones y comprobar
si los puntos y segmentos respetan las zonas de vuelo prohibido.

Las funciones serán compartidas por los tres algoritmos.
"""

import math

from configuracion import MARGEN_SEGURIDAD


# Tolerancia para evitar errores de precisión al comparar
# números decimales en operaciones geométricas.
EPSILON = 1e-9


# ============================================================
# 1. DISTANCIA ENTRE DOS PUNTOS
# ============================================================

def distancia(punto_a, punto_b):
    """
    Calcula la distancia euclídea entre dos puntos del plano.

    Parámetros:
        punto_a: coordenadas (x, y) del primer punto.
        punto_b: coordenadas (x, y) del segundo punto.

    Devuelve:
        Distancia entre ambos puntos en kilómetros.
    """

    diferencia_x = punto_b[0] - punto_a[0]
    diferencia_y = punto_b[1] - punto_a[1]

    return math.sqrt(diferencia_x ** 2 + diferencia_y ** 2)


# ============================================================
# 2. ORIENTACIÓN DE TRES PUNTOS
# ============================================================

def orientacion(a, b, c):
    """
    Determina la orientación de tres puntos mediante
    el determinante de los vectores AB y AC.

    Devuelve:
         0: puntos colineales.
         1: orientación antihoraria.
        -1: orientación horaria.
    """

    valor = (
        (b[0] - a[0]) * (c[1] - a[1])
        - (b[1] - a[1]) * (c[0] - a[0])
    )

    # Consideramos cero los valores extremadamente pequeños.
    if abs(valor) <= EPSILON:
        return 0

    if valor > 0:
        return 1

    return -1


# ============================================================
# 3. PERTENENCIA DE UN PUNTO A UN SEGMENTO
# ============================================================

def punto_en_segmento(punto, a, b):
    """
    Comprueba si un punto pertenece al segmento AB,
    incluyendo sus extremos.
    """

    # Si los puntos no están alineados, el punto no puede
    # pertenecer al segmento.
    if orientacion(a, b, punto) != 0:
        return False

    # Además de estar alineado, el punto debe encontrarse
    # dentro de los límites definidos por A y B.
    return (
        min(a[0], b[0]) - EPSILON
        <= punto[0]
        <= max(a[0], b[0]) + EPSILON
        and
        min(a[1], b[1]) - EPSILON
        <= punto[1]
        <= max(a[1], b[1]) + EPSILON
    )


# ============================================================
# 4. INTERSECCIÓN ENTRE DOS SEGMENTOS
# ============================================================

def segmentos_intersectan(a, b, c, d):
    """
    Comprueba si los segmentos AB y CD tienen algún
    punto en común.

    Detecta cruces, contactos en los extremos y solapamientos.

    Devuelve:
        True si existe intersección.
        False en caso contrario.
    """

    # Calculamos la orientación de los extremos de cada
    # segmento respecto al otro segmento.
    o1 = orientacion(a, b, c)
    o2 = orientacion(a, b, d)
    o3 = orientacion(c, d, a)
    o4 = orientacion(c, d, b)

    # Caso general: los segmentos se cruzan.
    if o1 * o2 < 0 and o3 * o4 < 0:
        return True

    # Casos especiales: un extremo pertenece al otro
    # segmento o existe un solapamiento.
    if o1 == 0 and punto_en_segmento(c, a, b):
        return True

    if o2 == 0 and punto_en_segmento(d, a, b):
        return True

    if o3 == 0 and punto_en_segmento(a, c, d):
        return True

    if o4 == 0 and punto_en_segmento(b, c, d):
        return True

    return False


# ============================================================
# 5. INCLUSIÓN DE UN PUNTO EN UN POLÍGONO
# ============================================================

def punto_en_poligono(punto, poligono):
    """
    Determina si un punto está dentro de un polígono
    mediante el método de lanzamiento de rayos (ray casting).

    Los puntos situados sobre los bordes o vértices también
    se consideran incluidos en el polígono.

    Se presupone un polígono simple de al menos tres vértices.
    """

    x, y = punto
    dentro = False

    numero_vertices = len(poligono)

    # Recorremos todos los lados del polígono.
    for i in range(numero_vertices):

        a = poligono[i]

        # El operador módulo permite unir el último
        # vértice con el primero y cerrar el polígono.
        b = poligono[(i + 1) % numero_vertices]

        # Los bordes de las zonas no-fly también
        # se consideran zonas prohibidas.
        if punto_en_segmento(punto, a, b):
            return True

        # Comprobamos si el lado cruza la altura del punto.
        # Esta condición evita contar dos veces un vértice.
        if (a[1] > y) != (b[1] > y):

            # Coordenada X donde el rayo horizontal
            # intersecta el lado del polígono.
            x_interseccion = (
                a[0]
                + (y - a[1]) * (b[0] - a[0])
                / (b[1] - a[1])
            )

            # Solo contamos intersecciones situadas
            # a la derecha del punto.
            if x < x_interseccion:
                dentro = not dentro

    # Un número impar de cruces indica que el punto
    # está dentro del polígono.
    return dentro


# ============================================================
# 6. INTERSECCIÓN DE UN SEGMENTO CON UN POLÍGONO
# ============================================================

def segmento_intersecta_poligono(a, b, poligono):
    """
    Comprueba si un segmento atraviesa, toca o está
    contenido dentro de un polígono.
    """

    # Comprobamos primero si alguno de los extremos
    # está dentro del polígono o sobre su borde.
    if punto_en_poligono(a, poligono):
        return True

    if punto_en_poligono(b, poligono):
        return True

    # Comprobamos la intersección del segmento
    # con cada uno de los lados del polígono.
    for i in range(len(poligono)):

        c = poligono[i]
        d = poligono[(i + 1) % len(poligono)]

        if segmentos_intersectan(a, b, c, d):
            return True

    return False


# ============================================================
# 7. DISTANCIA MÍNIMA ENTRE UN PUNTO Y UN SEGMENTO
# ============================================================

def distancia_punto_segmento(punto, a, b):
    """
    Calcula la distancia mínima entre un punto P
    y el segmento AB mediante proyección vectorial.
    """

    vector_x = b[0] - a[0]
    vector_y = b[1] - a[1]

    longitud_cuadrado = vector_x ** 2 + vector_y ** 2

    # Si A y B coinciden, el segmento se reduce a un punto.
    if longitud_cuadrado <= EPSILON ** 2:
        return distancia(punto, a)

    # Calculamos la posición de la proyección de P
    # sobre la recta que contiene al segmento AB.
    t = (
        (punto[0] - a[0]) * vector_x
        + (punto[1] - a[1]) * vector_y
    ) / longitud_cuadrado

    # Limitamos t al intervalo [0, 1] para que la
    # proyección permanezca dentro del segmento.
    t = max(0.0, min(1.0, t))

    proyeccion = (
        a[0] + t * vector_x,
        a[1] + t * vector_y
    )

    return distancia(punto, proyeccion)


# ============================================================
# 8. DISTANCIA MÍNIMA ENTRE UN PUNTO Y UN POLÍGONO
# ============================================================

def distancia_punto_poligono(punto, poligono):
    """
    Calcula la distancia mínima entre un punto
    y un polígono.

    Si el punto está dentro o sobre el borde,
    la distancia es cero.
    """

    if punto_en_poligono(punto, poligono):
        return 0.0

    distancia_minima = math.inf

    # Calculamos la distancia a todos los lados
    # y conservamos únicamente la menor.
    for i in range(len(poligono)):

        a = poligono[i]
        b = poligono[(i + 1) % len(poligono)]

        distancia_actual = distancia_punto_segmento(
            punto, a, b
        )

        distancia_minima = min(
            distancia_minima, distancia_actual
        )

    return distancia_minima


# ============================================================
# 9. DISTANCIA MÍNIMA ENTRE DOS SEGMENTOS
# ============================================================

def distancia_segmentos(a, b, c, d):
    """
    Calcula la distancia mínima entre los segmentos
    AB y CD en un plano bidimensional.
    """

    # Si los segmentos se tocan o se cruzan,
    # la distancia mínima es cero.
    if segmentos_intersectan(a, b, c, d):
        return 0.0

    # Si no intersectan, la distancia mínima se obtiene
    # comparando cada extremo con el segmento contrario.
    return min(
        distancia_punto_segmento(a, c, d),
        distancia_punto_segmento(b, c, d),
        distancia_punto_segmento(c, a, b),
        distancia_punto_segmento(d, a, b)
    )


# ============================================================
# 10. DISTANCIA ENTRE UN SEGMENTO Y UN POLÍGONO
# ============================================================

def distancia_segmento_poligono(a, b, poligono):
    """
    Calcula la distancia mínima entre un desplazamiento
    del dron y una zona prohibida.

    Se utilizará posteriormente para calcular el riesgo
    asociado a cada desplazamiento.
    """

    if segmento_intersecta_poligono(a, b, poligono):
        return 0.0

    distancia_minima = math.inf

    # Comparamos el segmento AB con todos los lados
    # del polígono.
    for i in range(len(poligono)):

        c = poligono[i]
        d = poligono[(i + 1) % len(poligono)]

        distancia_actual = distancia_segmentos(a, b, c, d)

        distancia_minima = min(
            distancia_minima, distancia_actual
        )

    return distancia_minima


# ============================================================
# 11. VALIDACIÓN DE PUNTOS
# ============================================================

def punto_seguro(punto, zonas_no_fly,
                 margen=MARGEN_SEGURIDAD):
    """
    Comprueba si un punto se encuentra fuera de todas
    las zonas prohibidas y respeta el margen de seguridad.

    Se utilizará al generar destinos y estaciones.
    """

    for poligono in zonas_no_fly:

        # No se permite ningún punto dentro de una
        # zona prohibida ni sobre su borde.
        if punto_en_poligono(punto, poligono):
            return False

        # Comprobamos también la distancia mínima
        # de seguridad respecto al polígono.
        if distancia_punto_poligono(punto, poligono) < margen:
            return False

    return True


# ============================================================
# 12. VALIDACIÓN DE DESPLAZAMIENTOS
# ============================================================

def segmento_seguro(a, b, zonas_no_fly,
                    margen=0.0):
    """
    Comprueba si el dron puede desplazarse en línea
    recta entre dos puntos sin atravesar ni tocar
    ninguna zona prohibida.

    Opcionalmente permite exigir un margen de seguridad
    adicional durante el desplazamiento.
    """

    for poligono in zonas_no_fly:

        # Cualquier intersección invalida el desplazamiento.
        if segmento_intersecta_poligono(a, b, poligono):
            return False

        # Si se solicita un margen adicional, comprobamos
        # también la distancia entre el segmento y la zona.
        if margen > 0:
            if distancia_segmento_poligono(
                a, b, poligono
            ) < margen:
                return False

    return True
