
import math
import random
import time

from grafo import construir_grafo
from pareto import actualizar_frontera
from validar_datasets import validar_ruta

from geo_heuristic.heuristica import (
    resolver as resolver_geometrico,
    calcular_escalas,
    CONFIGURACIONES_PESOS
)


# ============================================================
# 1. CONFIGURACIÓN DEL ALGORITMO
# ============================================================

TEMPERATURA_INICIAL = 1.0
TEMPERATURA_MINIMA = 0.001
FACTOR_ENFRIAMIENTO = 0.995
ITERACIONES_MAXIMAS = 1500
SEMILLA = 42


# ============================================================
# 2. FUNCIÓN OBJETIVO PONDERADA
# ============================================================

def calcular_coste(solucion, pesos, escalas):
    """
    Calcula el coste ponderado de una solución.

    Normaliza la distancia y el riesgo utilizando
    las mismas escalas que la heurística geométrica.

    El número de recargas se mantiene como
    un objetivo independiente.
    """

    peso_distancia, peso_riesgo, peso_recargas = pesos

    escala_distancia, escala_riesgo = escalas

    return (
        peso_distancia
        * solucion["distancia_total"]
        / escala_distancia

        + peso_riesgo
        * solucion["riesgo_total"]
        / escala_riesgo

        + peso_recargas
        * solucion["numero_recargas"]
    )


# ============================================================
# 3. GENERACIÓN DE SOLUCIONES VECINAS
# ============================================================

def generar_vecino(ruta, destinos, estaciones, rng):
    """
    Genera una nueva ruta mediante una modificación
    aleatoria de la ruta actual.

    Mantiene el hub inicial y final y conserva
    todos los destinos de entrega.

    La factibilidad geométrica y energética se
    comprobará posteriormente.
    """

    # Copiamos la ruta para no modificar la original.
    nueva_ruta = ruta.copy()

    # Identificamos las posiciones de los destinos.
    posiciones_destinos = [
        i
        for i in range(1, len(ruta) - 1)
        if ruta[i] in destinos
    ]

    # Identificamos las posiciones de las recargas.
    posiciones_recargas = [
        i
        for i in range(1, len(ruta) - 1)
        if ruta[i] in estaciones
    ]

    # Construimos la lista de operaciones disponibles.
    operaciones = []

    if len(posiciones_destinos) >= 2:

        operaciones.extend([
            "intercambiar",
            "invertir",
            "reubicar"
        ])

    if estaciones:

        operaciones.append("insertar_recarga")

    if posiciones_recargas:

        operaciones.append("eliminar_recarga")

    # Si no podemos realizar ninguna modificación,
    # devolvemos una copia de la ruta original.
    if not operaciones:

        return nueva_ruta

    operacion = rng.choice(operaciones)

    # --------------------------------------------------------
    # Intercambiar dos destinos.
    # --------------------------------------------------------

    if operacion == "intercambiar":

        i, j = rng.sample(
            posiciones_destinos,
            2
        )

        nueva_ruta[i], nueva_ruta[j] = (
            nueva_ruta[j],
            nueva_ruta[i]
        )

    # --------------------------------------------------------
    # Invertir un segmento de la ruta.
    # --------------------------------------------------------

    elif operacion == "invertir":

        i, j = sorted(
            rng.sample(posiciones_destinos, 2)
        )

        nueva_ruta[i:j + 1] = reversed(
            nueva_ruta[i:j + 1]
        )

    # --------------------------------------------------------
    # Cambiar la posición de un destino.
    # --------------------------------------------------------

    elif operacion == "reubicar":

        i = rng.choice(posiciones_destinos)

        nodo = nueva_ruta.pop(i)

        # No insertamos antes del hub inicial
        # ni después del hub final.
        j = rng.randrange(1, len(nueva_ruta))

        nueva_ruta.insert(j, nodo)

    # --------------------------------------------------------
    # Insertar una estación de recarga.
    # --------------------------------------------------------

    elif operacion == "insertar_recarga":

        estacion = rng.choice(sorted(estaciones))

        posicion = rng.randrange(
            1,
            len(nueva_ruta)
        )

        nueva_ruta.insert(posicion, estacion)

    # --------------------------------------------------------
    # Eliminar una estación de recarga.
    # --------------------------------------------------------

    elif operacion == "eliminar_recarga":

        posicion = rng.choice(
            posiciones_recargas
        )

        nueva_ruta.pop(posicion)

    return nueva_ruta


# ============================================================
# 4. EVALUACIÓN DE UNA RUTA
# ============================================================


def evaluar_ruta(instancia, grafo, ruta):
    """
    Comprueba todas las restricciones de una ruta.

    Devuelve sus objetivos si es factible.
    En caso contrario, devuelve None sin interrumpir
    la ejecución del algoritmo.
    """

    estaciones = {
        estacion["id"]
        for estacion in instancia["estaciones_recarga"]
    }

    # Evitamos repetir una estación entre dos entregas.
    # Estos ciclos son innecesarios con recarga completa
    # y costes no negativos.
    estaciones_usadas = set()

    for nodo in ruta:

        if nodo in estaciones:

            if nodo in estaciones_usadas:

                return None

            estaciones_usadas.add(nodo)

        else:

            estaciones_usadas.clear()

    # Comprobamos que todos los desplazamientos
    # existen en el grafo de visibilidad.
    for origen, destino in zip(ruta, ruta[1:]):

        if destino not in grafo.get(origen, {}):

            return None

    # Validamos las restricciones geométricas,
    # energéticas y de visitas a los destinos.
    try:

        solucion = validar_ruta(
            instancia,
            grafo,
            ruta
        )

    except ValueError:

        # Una ruta inválida es una situación esperada
        # durante la generación aleatoria de vecinos.
        # La descartamos y continuamos la búsqueda.
        return None

    # Comprobación adicional del resultado.
    if not solucion["valida"]:

        return None

    # Guardamos una copia de la ruta factible.
    solucion["ruta"] = ruta.copy()

    return solucion



# ============================================================
# 5. PROBABILIDAD DE ACEPTACIÓN
# ============================================================

def probabilidad_aceptacion(delta, temperatura):
    """
    Calcula la probabilidad de aceptar un vecino.

    Si el coste mejora o permanece igual,
    la aceptación es segura.

    Si empeora, depende de la temperatura.
    """

    if delta <= 0:

        return 1.0

    if temperatura <= 0:

        return 0.0

    return math.exp(
        -delta / temperatura
    )


# ============================================================
# 6. RECOCIDO PARA UNA CONFIGURACIÓN DE PESOS
# ============================================================

def ejecutar_recocido(
    instancia,
    grafo,
    solucion_inicial,
    pesos,
    escalas,
    frontera,
    rng,
    iteraciones_maximas,
    estadisticas
):
    """
    Ejecuta el recocido simulado para una
    configuración concreta de pesos.

    Actualiza la frontera global con todas las
    soluciones factibles no dominadas descubiertas.
    """

    destinos = {
        destino["id"]
        for destino in instancia["destinos"]
    }

    estaciones = {
        estacion["id"]
        for estacion in instancia["estaciones_recarga"]
    }

    # Inicializamos el estado actual.
    actual = solucion_inicial

    coste_actual = calcular_coste(
        actual,
        pesos,
        escalas
    )

    temperatura = TEMPERATURA_INICIAL

    iteracion = 0

    # Continuamos mientras no se alcance ninguno
    # de los criterios de parada.
    while (
        temperatura > TEMPERATURA_MINIMA
        and iteracion < iteraciones_maximas
    ):

        iteracion += 1

        estadisticas["iteraciones"] += 1

        # Generamos una modificación aleatoria.
        ruta_vecina = generar_vecino(
            actual["ruta"],
            destinos,
            estaciones,
            rng
        )

        # Evitamos evaluar modificaciones que
        # no han cambiado realmente la ruta.
        if ruta_vecina == actual["ruta"]:

            estadisticas["vecinos_sin_cambios"] += 1

            temperatura *= FACTOR_ENFRIAMIENTO

            continue

        estadisticas["vecinos_generados"] += 1

        # Validamos todas las restricciones.
        vecino = evaluar_ruta(
            instancia,
            grafo,
            ruta_vecina
        )

        if vecino is None:

            estadisticas["vecinos_invalidos"] += 1

            temperatura *= FACTOR_ENFRIAMIENTO

            continue

        estadisticas["vecinos_validos"] += 1

        vecino["pesos"] = list(pesos)

        # Conservamos cualquier solución no dominada,
        # independientemente de si después se acepta
        # como nuevo estado de la búsqueda.
        actualizar_frontera(
            frontera,
            vecino
        )

        # Calculamos la diferencia de costes.
        coste_vecino = calcular_coste(
            vecino,
            pesos,
            escalas
        )

        delta = coste_vecino - coste_actual

        probabilidad = probabilidad_aceptacion(
            delta,
            temperatura
        )

        # Aplicamos el criterio probabilístico
        # de aceptación del recocido simulado.
        if rng.random() < probabilidad:

            actual = vecino

            coste_actual = coste_vecino

            estadisticas["vecinos_aceptados"] += 1

            if delta < 0:

                estadisticas["mejoras_aceptadas"] += 1

            elif delta > 0:

                estadisticas["empeoramientos_aceptados"] += 1

            else:

                estadisticas["iguales_aceptados"] += 1

        else:

            estadisticas["vecinos_rechazados"] += 1

        # Reducimos progresivamente la temperatura.
        temperatura *= FACTOR_ENFRIAMIENTO


# ============================================================
# 7. FUNCIÓN PRINCIPAL DEL ALGORITMO
# ============================================================

def resolver(
    instancia,
    grafo=None,
    semilla=SEMILLA,
    iteraciones_maximas=ITERACIONES_MAXIMAS
):
    """
    Resuelve el problema mediante recocido simulado.

    Genera soluciones iniciales utilizando la
    heurística geométrica y las refina mediante
    modificaciones aleatorias.

    Devuelve una frontera de Pareto aproximada.
    """

    if iteraciones_maximas < 1:

        raise ValueError(
            "Las iteraciones deben ser mayores que cero."
        )

    # Generador pseudoaleatorio independiente.
    # Permite reproducir los experimentos.
    rng = random.Random(semilla)

    if grafo is None:

        grafo = construir_grafo(instancia)

    # Incluimos la generación de soluciones iniciales
    # en el tiempo total de la metaheurística.
    inicio = time.perf_counter()

    resultado_inicial = resolver_geometrico(
        instancia,
        grafo
    )

    tiempo_inicializacion = (
        time.perf_counter() - inicio
    )

    escalas = calcular_escalas(grafo)

    frontera = []

    soluciones_iniciales = []

    estadisticas = {
        "soluciones_iniciales": 0,
        "configuraciones_ejecutadas": 0,
        "iteraciones": 0,
        "vecinos_sin_cambios": 0,
        "vecinos_generados": 0,
        "vecinos_invalidos": 0,
        "vecinos_validos": 0,
        "vecinos_aceptados": 0,
        "mejoras_aceptadas": 0,
        "empeoramientos_aceptados": 0,
        "iguales_aceptados": 0,
        "vecinos_rechazados": 0
    }

    # Incorporamos las soluciones factibles iniciales.
    for solucion in resultado_inicial["frontera"]:

        validada = evaluar_ruta(
            instancia,
            grafo,
            solucion["ruta"]
        )

        if validada is not None:

            validada["pesos"] = solucion["pesos"]

            soluciones_iniciales.append(validada)

            actualizar_frontera(
                frontera,
                validada
            )

    estadisticas["soluciones_iniciales"] = len(
        soluciones_iniciales
    )

    # Registramos por separado el tiempo dedicado
    # al refinamiento mediante recocido.
    inicio_refinamiento = time.perf_counter()

    if soluciones_iniciales:

        # Ejecutamos una búsqueda por cada combinación
        # de pesos, manteniendo los tres objetivos.
        for pesos in CONFIGURACIONES_PESOS:

            estadisticas[
                "configuraciones_ejecutadas"
            ] += 1

            # Elegimos la mejor solución inicial
            # según los pesos de esta configuración.
            solucion_inicial = min(
                soluciones_iniciales,
                key=lambda solucion: calcular_coste(
                    solucion,
                    pesos,
                    escalas
                )
            )

            ejecutar_recocido(
                instancia,
                grafo,
                solucion_inicial,
                pesos,
                escalas,
                frontera,
                rng,
                iteraciones_maximas,
                estadisticas
            )

    # Ordenamos la frontera para facilitar
    # la comparación de los resultados.
    frontera.sort(
        key=lambda solucion: (
            solucion["distancia_total"],
            solucion["riesgo_total"],
            solucion["numero_recargas"]
        )
    )

    tiempo_refinamiento = (
        time.perf_counter() - inicio_refinamiento
    )

    tiempo_total = time.perf_counter() - inicio

    return {
        "algoritmo": "recocido_simulado",

        "estado": (
            "COMPLETADO"
            if frontera
            else "SIN_SOLUCION"
        ),

        # La metaheurística no garantiza optimalidad.
        "busqueda_completa": False,

        "semilla": semilla,

        "iteraciones_maximas": iteraciones_maximas,

        "temperatura_inicial": TEMPERATURA_INICIAL,

        "temperatura_minima": TEMPERATURA_MINIMA,

        "factor_enfriamiento": FACTOR_ENFRIAMIENTO,

        "tiempo_busqueda": tiempo_total,

        "tiempo_inicializacion": tiempo_inicializacion,

        "tiempo_refinamiento": tiempo_refinamiento,

        "numero_soluciones": len(frontera),

        "frontera": frontera,

        "estadisticas": estadisticas
    }
