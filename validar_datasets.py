
"""
Validación de conectividad y factibilidad energética
de las instancias del problema.

El objetivo es encontrar al menos una ruta completa
que respete las restricciones, sin buscar todavía
la solución óptima multiobjetivo.
"""

import json
import time

from pathlib import Path
from collections import Counter

from configuracion import TAMANOS_INSTANCIAS

from grafo import (
    construir_grafo,
    comprobar_conectividad,
    estadisticas_grafo
)

from geometria import segmento_seguro


# ============================================================
# 1. CONFIGURACIÓN
# ============================================================

DIRECTORIO_PROYECTO = Path(__file__).resolve().parent

DIRECTORIO_DATASETS = DIRECTORIO_PROYECTO / "datasets"

DIRECTORIO_VALIDACIONES = (
    DIRECTORIO_PROYECTO / "resultados" / "validaciones"
)

# Tiempo máximo de búsqueda por instancia, en segundos.
TIEMPO_MAXIMO = 10.0

# Tolerancia para las comparaciones de batería.
EPSILON = 1e-9


# ============================================================
# 2. CARGA DE UNA INSTANCIA
# ============================================================

def cargar_instancia(numero_destinos):
    """
    Carga una instancia desde su archivo JSON.
    """

    ruta = (
        DIRECTORIO_DATASETS
        / f"instancia_{numero_destinos}.json"
    )

    with open(ruta, "r", encoding="utf-8") as archivo:

        return json.load(archivo)


# ============================================================
# 3. BÚSQUEDA DE UNA RUTA FACTIBLE
# ============================================================

def buscar_ruta_factible(instancia, grafo):
    """
    Intenta encontrar una ruta que visite todos los
    destinos una sola vez y regrese al hub.

    Permite utilizar estaciones de recarga varias veces,
    pero evita ciclos de recarga sin realizar entregas.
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

    inicio = time.perf_counter()

    def explorar(actual, pendientes, bateria,
                 ruta, estaciones_usadas):
        """
        Explora recursivamente los posibles movimientos.

        Si una elección conduce a un camino sin salida,
        retrocede y prueba otra alternativa.
        """

        # Controlamos el tiempo máximo de búsqueda.
        if time.perf_counter() - inicio > TIEMPO_MAXIMO:
            raise TimeoutError

        # Si hemos realizado todas las entregas,
        # intentamos regresar directamente al hub.
        if not pendientes:

            arista_hub = grafo[actual].get(hub)

            if arista_hub is not None:

                if arista_hub["consumo"] <= bateria + EPSILON:

                    return ruta + [hub]

        candidatos = []

        # Buscamos destinos pendientes que sean
        # accesibles con la batería disponible.
        for destino in pendientes:

            arista = grafo[actual].get(destino)

            if arista is None:
                continue

            if arista["consumo"] > bateria + EPSILON:
                continue

            bateria_restante = bateria - arista["consumo"]

            # Comprobamos que, después de la entrega,
            # exista alguna salida energéticamente posible.
            posibles_salidas = (
                (pendientes - {destino}) | estaciones
            )

            # Solo permitimos regresar al hub cuando
            # se han completado todas las entregas.
            if len(pendientes) == 1:
                posibles_salidas.add(hub)

            tiene_salida = any(
                siguiente in grafo[destino]
                and grafo[destino][siguiente]["consumo"]
                <= bateria_restante + EPSILON
                for siguiente in posibles_salidas
            )

            if tiene_salida:

                candidatos.append(
                    (arista["distancia"], destino)
                )

        # Probamos primero los destinos más cercanos.
        # El identificador resuelve posibles empates.
        candidatos.sort()

        for _, destino in candidatos:

            consumo = grafo[actual][destino]["consumo"]

            resultado = explorar(
                destino,
                pendientes - {destino},
                bateria - consumo,
                ruta + [destino],

                # Al realizar una entrega reiniciamos
                # el control de estaciones utilizadas.
                set()
            )

            if resultado is not None:
                return resultado

        # Si no podemos continuar con una entrega,
        # intentamos utilizar una estación de recarga.
        recargas_posibles = []

        for estacion in estaciones:

            # Evitamos ciclos entre estaciones cuando
            # no se ha realizado ninguna nueva entrega.
            if estacion in estaciones_usadas:
                continue

            arista = grafo[actual].get(estacion)

            if arista is None:
                continue

            if arista["consumo"] <= bateria + EPSILON:

                recargas_posibles.append(
                    (arista["distancia"], estacion)
                )

        # Priorizamos las estaciones más cercanas.
        recargas_posibles.sort()

        for _, estacion in recargas_posibles:

            # Al llegar a una estación recuperamos
            # la capacidad completa de la batería.
            resultado = explorar(
                estacion,
                pendientes,
                capacidad,
                ruta + [estacion],
                estaciones_usadas | {estacion}
            )

            if resultado is not None:
                return resultado

        # No existe una continuación válida desde
        # este estado. Retrocedemos.
        return None

    try:

        ruta = explorar(
            hub,
            destinos,
            bateria_inicial,
            [hub],
            set()
        )

    except TimeoutError:

        return {
            "estado": "TIMEOUT",
            "ruta": None
        }

    if ruta is None:

        return {
            "estado": "SIN_RUTA_EN_EL_MODELO",
            "ruta": None
        }

    return {
        "estado": "RUTA_ENCONTRADA",
        "ruta": ruta
    }


# ============================================================
# 4. VALIDACIÓN INDEPENDIENTE DE LA RUTA
# ============================================================

def validar_ruta(instancia, grafo, ruta):
    """
    Comprueba nuevamente una ruta completa.

    Verifica el orden de visitas, las intersecciones
    geométricas y el consumo energético de cada tramo.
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

    puntos = (
        [instancia["hub"]]
        + instancia["destinos"]
        + instancia["estaciones_recarga"]
    )

    coordenadas = {
        punto["id"]: punto["coordenadas"]
        for punto in puntos
    }

    poligonos = [
        zona["vertices"]
        for zona in instancia["zonas_no_fly"]
    ]

    capacidad = instancia["bateria"]["capacidad"]
    bateria = instancia["bateria"]["inicial"]

    distancia_total = 0.0
    riesgo_total = 0.0
    consumo_total = 0.0
    numero_recargas = 0

    historial_bateria = [bateria]

    # Comprobamos que la ruta no esté vacía.
    if not ruta or len(ruta) < 2:
        raise ValueError("La ruta está vacía.")

    # Verificamos el punto de inicio y final.
    if ruta[0] != hub or ruta[-1] != hub:
        raise ValueError("Inicio o final incorrecto.")

    # El hub no puede aparecer durante el recorrido.
    if hub in ruta[1:-1]:
        raise ValueError("Regreso intermedio al hub.")

    # Contamos las visitas realizadas a los destinos.
    visitas = Counter(
        nodo for nodo in ruta
        if nodo in destinos
    )

    # Todos los destinos deben aparecer exactamente
    # una vez en la ruta.
    if visitas != Counter(destinos):
        raise ValueError("Visitas incorrectas.")

    # Recorremos todos los desplazamientos consecutivos.
    for origen, destino in zip(ruta, ruta[1:]):

        if origen not in grafo or destino not in grafo[origen]:

            raise ValueError(
                f"Arista inválida: {origen} -> {destino}"
            )

        # Repetimos la comprobación geométrica.
        if not segmento_seguro(
            coordenadas[origen],
            coordenadas[destino],
            poligonos
        ):

            raise ValueError(
                f"Intersección no-fly: {origen} -> {destino}"
            )

        pesos = grafo[origen][destino]

        # Descontamos la batería consumida.
        bateria -= pesos["consumo"]

        # Comprobamos que la batería no sea negativa.
        if bateria < -EPSILON:

            raise ValueError(
                f"Batería insuficiente: {origen} -> {destino}"
            )

        # Evitamos pequeños valores negativos producidos
        # únicamente por la precisión decimal.
        bateria = max(0.0, bateria)

        distancia_total += pesos["distancia"]
        riesgo_total += pesos["riesgo"]
        consumo_total += pesos["consumo"]

        # Si llegamos a una estación, recargamos.
        if destino in estaciones:

            numero_recargas += 1
            bateria = capacidad

        historial_bateria.append(bateria)

    return {
        "valida": True,
        "destinos_visitados": len(visitas),
        "distancia_total": distancia_total,
        "riesgo_total": riesgo_total,
        "consumo_total": consumo_total,
        "numero_recargas": numero_recargas,
        "bateria_final": bateria,
        "historial_bateria": historial_bateria
    }


# ============================================================
# 5. GUARDAR LOS RESULTADOS
# ============================================================

def guardar_validacion(numero_destinos, resultado):
    """
    Guarda los resultados de la validación en JSON.
    """

    DIRECTORIO_VALIDACIONES.mkdir(
        parents=True,
        exist_ok=True
    )

    ruta = (
        DIRECTORIO_VALIDACIONES
        / f"validacion_{numero_destinos}.json"
    )

    with open(ruta, "w", encoding="utf-8") as archivo:

        json.dump(
            resultado,
            archivo,
            indent=4,
            ensure_ascii=False
        )


# ============================================================
# 6. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """
    Comprueba la conectividad y la factibilidad
    energética de las cuatro instancias.
    """

    print("VALIDACIÓN DE DATASETS")
    print("=" * 60)

    for numero_destinos in TAMANOS_INSTANCIAS:

        instancia = cargar_instancia(numero_destinos)

        grafo = construir_grafo(instancia)

        estadisticas = estadisticas_grafo(grafo)

        conectividad = comprobar_conectividad(
            grafo,
            instancia["hub"]["id"]
        )

        print(f"\nINSTANCIA: {numero_destinos} destinos")
        print("-" * 60)

        print(f"Nodos: {estadisticas['nodos']}")

        print(
            f"Aristas válidas: "
            f"{estadisticas['aristas_validas']}"
        )

        print(
            f"Aristas descartadas: "
            f"{estadisticas['aristas_descartadas']}"
        )

        print(
            f"Densidad: "
            f"{estadisticas['densidad']:.2%}"
        )

        print(
            "Conectividad:",
            "CORRECTA" if conectividad["conectado"]
            else "INCORRECTA"
        )

        resultado = {
            "estadisticas": estadisticas,
            "conectividad": conectividad
        }

        # Si el grafo no está conectado, no intentamos
        # construir una ruta completa.
        if not conectividad["conectado"]:

            resultado["estado"] = "NO_CONECTADO"

            guardar_validacion(
                numero_destinos, resultado
            )

            continue

        # Buscamos una ruta energéticamente factible.
        busqueda = buscar_ruta_factible(
            instancia, grafo
        )

        resultado.update(busqueda)

        print(
            f"Estado de búsqueda: {busqueda['estado']}"
        )

        if busqueda["ruta"] is not None:

            ruta = busqueda["ruta"]

            # Validamos independientemente la ruta.
            validacion = validar_ruta(
                instancia, grafo, ruta
            )

            resultado["validacion_ruta"] = validacion

            print("Factibilidad energética: CORRECTA")

            print("Ruta:", " -> ".join(ruta))

            print(
                f"Destinos visitados: "
                f"{validacion['destinos_visitados']}"
            )

            print(
                f"Distancia total: "
                f"{validacion['distancia_total']:.3f} km"
            )

            print(
                f"Riesgo acumulado: "
                f"{validacion['riesgo_total']:.3f}"
            )

            print(
                f"Recargas: "
                f"{validacion['numero_recargas']}"
            )

            print(
                f"Batería final: "
                f"{validacion['bateria_final']:.3f}"
            )

        else:

            print("Factibilidad energética: NO DEMOSTRADA")

        guardar_validacion(
            numero_destinos, resultado
        )

    print("\n" + "=" * 60)
    print("Proceso de validación finalizado.")


if __name__ == "__main__":
    main()
