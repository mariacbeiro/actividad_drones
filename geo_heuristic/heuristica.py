
"""
Algoritmo heurístico geométrico multiobjetivo.

Combina un grafo de visibilidad, una selección voraz
ponderada y una búsqueda en haz (Beam Search).

Genera rutas factibles considerando tres objetivos:
    - Minimizar la distancia total.
    - Minimizar el riesgo acumulado.
    - Minimizar el número de recargas.

No garantiza encontrar la frontera de Pareto óptima.
"""

import time

from grafo import construir_grafo
from pareto import actualizar_frontera
from validar_datasets import validar_ruta


# ============================================================
# 1. CONFIGURACIÓN DEL ALGORITMO
# ============================================================

EPSILON = 1e-9

# Número máximo de rutas parciales conservadas
# después de visitar cada nuevo destino.
ANCHO_HAZ = 10

# Configuraciones de pesos para generar soluciones
# con diferentes preferencias de optimización.
CONFIGURACIONES_PESOS = [
    (1.0, 0.0, 0.0),
    (0.0, 1.0, 0.0),
    (0.0, 0.0, 1.0),
    (0.5, 0.5, 0.0),
    (0.5, 0.0, 0.5),
    (0.0, 0.5, 0.5),
    (1 / 3, 1 / 3, 1 / 3),
    (0.6, 0.2, 0.2),
    (0.2, 0.6, 0.2),
    (0.2, 0.2, 0.6)
]


# ============================================================
# 2. NORMALIZACIÓN DE LOS OBJETIVOS
# ============================================================

def calcular_escalas(grafo):
    """
    Obtiene valores de referencia para normalizar
    la distancia y el riesgo.

    Se utilizan los mayores costes de las aristas
    existentes en el grafo de visibilidad.
    """

    distancias = []
    riesgos = []

    for vecinos in grafo.values():

        for arista in vecinos.values():

            distancias.append(arista["distancia"])
            riesgos.append(arista["riesgo"])

    # Evitamos divisiones entre cero, incluso
    # cuando el grafo no contiene aristas.
    escala_distancia = max(
        max(distancias, default=0.0),
        EPSILON
    )

    escala_riesgo = max(
        max(riesgos, default=0.0),
        EPSILON
    )

    return escala_distancia, escala_riesgo


def calcular_puntuacion(estado, pesos, escalas):
    """
    Calcula la puntuación ponderada de una ruta parcial.

    Una puntuación menor indica una alternativa
    más prometedora según los pesos seleccionados.
    """

    peso_distancia, peso_riesgo, peso_recargas = pesos

    escala_distancia, escala_riesgo = escalas

    return (
        peso_distancia
        * estado["distancia"] / escala_distancia

        + peso_riesgo
        * estado["riesgo"] / escala_riesgo

        + peso_recargas
        * estado["recargas"]
    )


# ============================================================
# 3. GENERACIÓN DE DESPLAZAMIENTOS FACTIBLES
# ============================================================

def generar_desplazamientos(
    grafo,
    origen,
    destino,
    estaciones,
    bateria,
    capacidad
):
    """
    Genera desplazamientos factibles entre dos nodos.

    Un desplazamiento puede ser directo o pasar por
    una o varias estaciones de recarga.

    No se permite visitar otros destinos intermedios
    ni repetir estaciones dentro del desplazamiento.
    """

    desplazamientos = []

    def explorar(
        actual,
        bateria_actual,
        camino,
        distancia,
        riesgo,
        recargas,
        estaciones_usadas
    ):
        """
        Explora conexiones directas y conexiones
        mediante estaciones de recarga.
        """

        # Primero comprobamos si podemos llegar
        # directamente al destino solicitado.
        arista = grafo[actual].get(destino)

        if (
            arista is not None
            and arista["consumo"]
            <= bateria_actual + EPSILON
        ):

            desplazamientos.append({
                "camino": camino + [destino],

                "distancia":
                    distancia + arista["distancia"],

                "riesgo":
                    riesgo + arista["riesgo"],

                "recargas": recargas,

                "bateria": max(
                    0.0,
                    bateria_actual - arista["consumo"]
                )
            })

        # También exploramos desplazamientos que
        # incluyen estaciones de recarga.
        for estacion in sorted(estaciones):

            # Evitamos permanecer en el mismo nodo
            # y repetir estaciones innecesariamente.
            if (
                estacion == actual
                or estacion in estaciones_usadas
            ):
                continue

            arista = grafo[actual].get(estacion)

            # Si no existe la arista, el tramo no
            # pertenece al grafo de visibilidad.
            if arista is None:
                continue

            # Comprobamos la batería antes de volar.
            if (
                arista["consumo"]
                > bateria_actual + EPSILON
            ):
                continue

            # Al llegar a la estación se realiza
            # una recarga completa de la batería.
            explorar(
                estacion,
                capacidad,
                camino + [estacion],
                distancia + arista["distancia"],
                riesgo + arista["riesgo"],
                recargas + 1,
                estaciones_usadas | {estacion}
            )

    # El desplazamiento comienza en el nodo actual.
    # El origen no se incluye en el camino devuelto
    # para evitar duplicarlo al concatenar rutas.
    explorar(
        origen,
        bateria,
        [],
        0.0,
        0.0,
        0,
        set()
    )

    return desplazamientos


# ============================================================
# 4. AMPLIACIÓN DE UNA RUTA PARCIAL
# ============================================================

def ampliar_estado(estado, destino, desplazamiento):
    """
    Construye un nuevo estado añadiendo un
    desplazamiento a la ruta parcial existente.
    """

    return {
        "actual": destino,

        "pendientes":
            estado["pendientes"] - {destino},

        "ruta":
            estado["ruta"] + desplazamiento["camino"],

        "distancia":
            estado["distancia"]
            + desplazamiento["distancia"],

        "riesgo":
            estado["riesgo"]
            + desplazamiento["riesgo"],

        "recargas":
            estado["recargas"]
            + desplazamiento["recargas"],

        "bateria":
            desplazamiento["bateria"]
    }


# ============================================================
# 4.1. CONECTIVIDAD GEOMÉTRICA DE LOS NODOS
# ============================================================

def calcular_conectividad(grafo, estaciones):
    """
    Determina qué nodos pueden conectarse directamente
    o mediante estaciones de recarga.

    No permite utilizar otros destinos como puntos
    intermedios.

    No considera la batería, por lo que representa
    una estimación optimista de la conectividad.
    """

    conectividad = {}

    for origen in grafo:

        alcanzables = set()

        estaciones_visitadas = set()

        pila = [origen]

        while pila:

            actual = pila.pop()

            for vecino in grafo[actual]:

                # El nodo es geométricamente alcanzable.
                alcanzables.add(vecino)

                # Solo podemos continuar la exploración
                # a través de estaciones de recarga.
                if (
                    vecino in estaciones
                    and vecino not in estaciones_visitadas
                ):

                    estaciones_visitadas.add(vecino)

                    pila.append(vecino)

        # No necesitamos conexiones de un nodo
        # consigo mismo.
        alcanzables.discard(origen)

        conectividad[origen] = alcanzables

    return conectividad


def estado_completable(estado, hub, conectividad):
    """
    Comprueba condiciones necesarias de conectividad
    para poder completar una ruta parcial.

    No garantiza que exista una ruta completa,
    pero permite descartar estados imposibles.
    """

    actual = estado["actual"]

    pendientes = estado["pendientes"]

    # Si hemos visitado todos los destinos,
    # debemos poder regresar al hub.
    if not pendientes:

        return hub in conectividad[actual]

    # Debemos poder continuar hacia algún destino.
    if not (
        conectividad[actual] & pendientes
    ):

        return False

    # Los posibles orígenes de los desplazamientos
    # son el nodo actual y los destinos pendientes.
    origenes = pendientes | {actual}

    # Los posibles destinos son los pendientes
    # y el hub final.
    destinos = pendientes | {hub}

    # Cada destino pendiente debe disponer de
    # al menos una posible conexión de entrada.
    for destino in pendientes:

        if not any(
            destino in conectividad[origen]
            for origen in origenes
            if origen != destino
        ):

            return False

        # Cada destino pendiente debe disponer
        # de al menos una conexión de salida.
        if not (
            conectividad[destino]
            & (destinos - {destino})
        ):

            return False

    # Al menos uno de los destinos pendientes
    # debe permitir regresar al hub.
    if not any(
        hub in conectividad[destino]
        for destino in pendientes
    ):

        return False

    return True


# ============================================================
# 4.2. ESTIMACIÓN DEL COSTE PENDIENTE
# ============================================================

def calcular_costes_minimos(grafo):
    """
    Calcula los costes mínimos de entrada y salida
    de cada nodo del grafo.

    Se utilizan para estimar la distancia y el riesgo
    necesarios para completar una ruta parcial.
    """

    minimos = {
        nodo: {
            "distancia_entrada": float("inf"),
            "riesgo_entrada": float("inf"),
            "distancia_salida": float("inf"),
            "riesgo_salida": float("inf")
        }
        for nodo in grafo
    }

    for origen, vecinos in grafo.items():

        for destino, arista in vecinos.items():

            minimos[destino]["distancia_entrada"] = min(
                minimos[destino]["distancia_entrada"],
                arista["distancia"]
            )

            minimos[destino]["riesgo_entrada"] = min(
                minimos[destino]["riesgo_entrada"],
                arista["riesgo"]
            )

            minimos[origen]["distancia_salida"] = min(
                minimos[origen]["distancia_salida"],
                arista["distancia"]
            )

            minimos[origen]["riesgo_salida"] = min(
                minimos[origen]["riesgo_salida"],
                arista["riesgo"]
            )

    return minimos


def estimar_coste_pendiente(
    estado,
    hub,
    minimos,
    pesos,
    escalas
):
    """
    Estima el coste mínimo necesario para visitar
    los destinos pendientes y regresar al hub.

    Combina los costes mínimos de entrada y salida.
    """

    nodos_entrada = estado["pendientes"] | {hub}

    nodos_salida = (
        estado["pendientes"] | {estado["actual"]}
    )

    distancia_entrada = sum(
        minimos[nodo]["distancia_entrada"]
        for nodo in sorted(nodos_entrada)
    )

    distancia_salida = sum(
        minimos[nodo]["distancia_salida"]
        for nodo in sorted(nodos_salida)
    )

    riesgo_entrada = sum(
        minimos[nodo]["riesgo_entrada"]
        for nodo in sorted(nodos_entrada)
    )

    riesgo_salida = sum(
        minimos[nodo]["riesgo_salida"]
        for nodo in sorted(nodos_salida)
    )

    distancia_pendiente = max(
        distancia_entrada,
        distancia_salida
    )

    riesgo_pendiente = max(
        riesgo_entrada,
        riesgo_salida
    )

    peso_distancia, peso_riesgo, _ = pesos

    escala_distancia, escala_riesgo = escalas

    estimacion = 0.0

    # Solo calculamos los objetivos con peso positivo.
    # Así evitamos operaciones como 0 * infinito.
    if peso_distancia > 0:

        estimacion += (
            peso_distancia
            * distancia_pendiente
            / escala_distancia
        )

    if peso_riesgo > 0:

        estimacion += (
            peso_riesgo
            * riesgo_pendiente
            / escala_riesgo
        )

    # No suponemos recargas futuras obligatorias,
    # ya que podrían no ser necesarias.
    return estimacion



# ============================================================
# 5. SELECCIÓN DE LAS MEJORES RUTAS PARCIALES
# ============================================================

def seleccionar_mejores(
    candidatos,
    pesos,
    escalas,
    ancho_haz,
    hub=None,
    minimos=None,
    cache_estimaciones=None
):
    """
    Selecciona las mejores rutas parciales utilizando
    el coste acumulado y el coste pendiente estimado.

    Utiliza una caché para evitar repetir estimaciones
    correspondientes al mismo estado geométrico.
    """

    # Si no recibimos una caché externa,
    # creamos una para esta llamada.
    if cache_estimaciones is None:

        cache_estimaciones = {}

    def puntuacion_total(estado):
        """
        Calcula la puntuación total estimada
        de una ruta parcial.
        """

        # El coste acumulado depende de la ruta
        # concreta y debe calcularse individualmente.
        acumulado = calcular_puntuacion(
            estado,
            pesos,
            escalas
        )

        # Mantenemos la compatibilidad con las
        # pruebas unitarias originales.
        if hub is None or minimos is None:

            return acumulado

        # El coste pendiente depende del nodo actual,
        # los destinos pendientes, los pesos y escalas.
        clave = (
            estado["actual"],
            frozenset(estado["pendientes"]),
            tuple(pesos),
            tuple(escalas)
        )

        # Calculamos la estimación únicamente
        # cuando no está almacenada.
        if clave not in cache_estimaciones:

            cache_estimaciones[clave] = (
                estimar_coste_pendiente(
                    estado,
                    hub,
                    minimos,
                    pesos,
                    escalas
                )
            )

        # Recuperamos la estimación almacenada.
        pendiente = cache_estimaciones[clave]

        return acumulado + pendiente

    # Ordenamos los candidatos manteniendo los
    # mismos criterios de desempate anteriores.
    candidatos.sort(
        key=lambda estado: (
            puntuacion_total(estado),
            estado["recargas"],
            estado["distancia"],
            estado["riesgo"],
            -estado["bateria"],
            tuple(estado["ruta"])
        )
    )

    # Conservamos únicamente los mejores estados
    # según el ancho del haz establecido.
    return candidatos[:ancho_haz]



# ============================================================
# 6. CONSTRUCCIÓN HEURÍSTICA DE RUTAS
# ============================================================

def construir_rutas(
    instancia,
    grafo,
    pesos,
    escalas,
    ancho_haz,
    estadisticas
):
    """
    Construye rutas completas para una configuración
    concreta de pesos mediante búsqueda en haz.
    """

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

    # Calculamos la conectividad geométrica y los
    # costes mínimos necesarios para orientar la búsqueda.
    conectividad = calcular_conectividad(
        grafo,
        estaciones
    )

    minimos = calcular_costes_minimos(grafo)

    # Almacenamos las comprobaciones de conectividad
    # que ya hemos realizado durante esta búsqueda.
    cache_conectividad = {}

    # Almacenamos las estimaciones del coste pendiente.
    cache_estimaciones = {}

    # Estado inicial del dron en el hub.
    estado_inicial = {
        "actual": hub,
        "pendientes": destinos,
        "ruta": [hub],
        "distancia": 0.0,
        "riesgo": 0.0,
        "recargas": 0,
        "bateria": bateria_inicial
    }

    haz = [estado_inicial]

    # Cada iteración incorpora exactamente un
    # nuevo destino a las rutas parciales.
    for _ in range(len(destinos)):

        candidatos = []

        for estado in haz:

            estadisticas["estados_explorados"] += 1

            for destino in sorted(estado["pendientes"]):

                # Buscamos desplazamientos que respeten
                # la visibilidad y la autonomía del dron.
                desplazamientos = generar_desplazamientos(
                    grafo,
                    estado["actual"],
                    destino,
                    estaciones,
                    estado["bateria"],
                    capacidad
                )

                if not desplazamientos:

                    estadisticas[
                        "destinos_no_alcanzables"
                    ] += 1

                for desplazamiento in desplazamientos:

                    nuevo_estado = ampliar_estado(
                        estado,
                        destino,
                        desplazamiento
                    )

                    # Contabilizamos todos los candidatos generados,
                    # incluidos los descartados por conectividad.
                    estadisticas[
                        "candidatos_generados"
                    ] += 1

                    # Identificamos el estado mediante el nodo actual
                    # y el conjunto de destinos que quedan pendientes.
                    clave = (
                        nuevo_estado["actual"],
                        frozenset(nuevo_estado["pendientes"])
                    )

                    # Solo calculamos la conectividad si todavía
                    # no conocemos el resultado para este estado.
                    if clave not in cache_conectividad:

                        cache_conectividad[clave] = estado_completable(
                            nuevo_estado,
                            hub,
                            conectividad
                        )

                    # Reutilizamos el resultado almacenado.
                    if not cache_conectividad[clave]:

                        estadisticas[
                            "podas_conectividad"
                        ] += 1

                        continue

                    candidatos.append(nuevo_estado)

        # Si no existen alternativas, esta configuración
        # de pesos no ha conseguido completar una ruta.
        if not candidatos:
            return []

        # Reutilizamos las estimaciones calculadas
        # en los distintos niveles de la búsqueda.
        haz = seleccionar_mejores(
            candidatos,
            pesos,
            escalas,
            ancho_haz,
            hub,
            minimos,
            cache_estimaciones
        )

        estadisticas["estados_descartados"] += (
            len(candidatos) - len(haz)
        )

    # Todos los estados conservados han visitado
    # exactamente una vez cada destino.
    soluciones = []

    for estado in haz:

        # Buscamos un regreso factible al hub,
        # incluyendo recargas si fueran necesarias.
        regresos = generar_desplazamientos(
            grafo,
            estado["actual"],
            hub,
            estaciones,
            estado["bateria"],
            capacidad
        )

        for regreso in regresos:

            ruta_completa = (
                estado["ruta"] + regreso["camino"]
            )

            estadisticas["soluciones_evaluadas"] += 1

            # Reutilizamos el validador común para
            # comprobar la ruta completa.
            solucion = validar_ruta(
                instancia,
                grafo,
                ruta_completa
            )

            if not solucion["valida"]:

                estadisticas["soluciones_invalidas"] += 1

                continue

            solucion["ruta"] = ruta_completa

            # Guardamos los pesos que originaron
            # la solución para facilitar su análisis.
            solucion["pesos"] = list(pesos)

            soluciones.append(solucion)

    return soluciones


# ============================================================
# 7. RESOLUCIÓN MULTIOBJETIVO
# ============================================================

def resolver(
    instancia,
    grafo=None,
    ancho_haz=ANCHO_HAZ
):
    """
    Ejecuta la heurística con diferentes pesos
    y construye una frontera de Pareto aproximada.
    """

    if ancho_haz < 1:
        raise ValueError(
            "El ancho del haz debe ser positivo."
        )

    # Si no se proporciona un grafo, se construye
    # utilizando las funciones geométricas comunes.
    if grafo is None:
        grafo = construir_grafo(instancia)

    escalas = calcular_escalas(grafo)

    frontera = []

    estadisticas = {
        "configuraciones_ejecutadas": 0,
        "configuraciones_con_solucion": 0,
        "estados_explorados": 0,
        "candidatos_generados": 0,
        "estados_descartados": 0,
        "podas_conectividad": 0,
        "destinos_no_alcanzables": 0,
        "soluciones_evaluadas": 0,
        "soluciones_invalidas": 0
    }

    inicio = time.perf_counter()

    # Ejecutamos una búsqueda independiente para
    # cada configuración de pesos.
    for pesos in CONFIGURACIONES_PESOS:

        estadisticas[
            "configuraciones_ejecutadas"
        ] += 1

        soluciones = construir_rutas(
            instancia,
            grafo,
            pesos,
            escalas,
            ancho_haz,
            estadisticas
        )

        if soluciones:

            estadisticas[
                "configuraciones_con_solucion"
            ] += 1

        # Conservamos exclusivamente las soluciones
        # no dominadas respecto a los tres objetivos.
        for solucion in soluciones:

            actualizar_frontera(
                frontera,
                solucion
            )

    tiempo = time.perf_counter() - inicio

    # Ordenamos la frontera para facilitar
    # la lectura y comparación de resultados.
    frontera.sort(
        key=lambda solucion: (
            solucion["distancia_total"],
            solucion["riesgo_total"],
            solucion["numero_recargas"]
        )
    )

    return {
        "algoritmo": "heuristica_geometrica",

        "estado": (
            "COMPLETADO"
            if frontera
            else "SIN_SOLUCION"
        ),

        # La heurística no realiza una exploración
        # exhaustiva del espacio de soluciones.
        "busqueda_completa": False,

        "tiempo_busqueda": tiempo,

        "ancho_haz": ancho_haz,

        "numero_soluciones": len(frontera),

        "frontera": frontera,

        "estadisticas": estadisticas
    }
