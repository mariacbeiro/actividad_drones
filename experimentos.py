
"""
Ejecución automatizada de los experimentos de
planificación multiobjetivo de rutas de drones.

Permite comparar los tres algoritmos mediante
cinco réplicas por instancia, midiendo tiempo,
memoria pico y calidad de las fronteras de Pareto.
"""

import argparse
import csv
import json
import platform
import sys
import time

from pathlib import Path
from datetime import datetime

from grafo import construir_grafo
from integracion import ALGORITMOS

from mediciones import (
    ejecutar_replica,
    calcular_estadisticas
)

from metricas import (
    calcular_limites,
    evaluar_frontera,
    PUNTO_REFERENCIA
)

from pareto import actualizar_frontera


# ============================================================
# 1. CONFIGURACIÓN EXPERIMENTAL
# ============================================================

TAMANOS = [10, 15, 20, 25]

NUMERO_REPLICAS = 5

SEMILLA_INICIAL = 42

TIEMPO_MAXIMO_BB = 10

ANCHO_HAZ = 10

ITERACIONES_MAXIMAS = 1500

DIRECTORIO_DATASETS = Path("datasets")

DIRECTORIO_RESULTADOS = Path(
    "resultados/experimentos"
)


# ============================================================
# 2. CARGA Y GUARDADO DE ARCHIVOS
# ============================================================

def cargar_instancia(numero_destinos):
    """Carga una instancia experimental desde JSON."""

    ruta = DIRECTORIO_DATASETS / (
        f"instancia_{numero_destinos}.json"
    )

    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


def guardar_json(datos, ruta):
    """Guarda los resultados en formato JSON."""

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(ruta, "w", encoding="utf-8") as archivo:

        json.dump(
            datos,
            archivo,
            indent=4,
            ensure_ascii=False
        )


def guardar_csv(filas, ruta):
    """Guarda una colección de registros en formato CSV."""

    if not filas:
        return

    ruta.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        ruta,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=list(filas[0].keys()),
            delimiter=";"
        )

        escritor.writeheader()
        escritor.writerows(filas)


# ============================================================
# 3. EJECUCIÓN DE LOS ALGORITMOS
# ============================================================

def ejecutar_experimentos(
    tamanos,
    numero_replicas,
    directorio
):
    """Ejecuta todas las combinaciones experimentales."""

    resultados = []

    total = (
        len(tamanos)
        * len(ALGORITMOS)
        * numero_replicas
    )

    contador = 0

    for numero_destinos in tamanos:

        # Construimos el grafo una única vez
        # para cada instancia.
        instancia = cargar_instancia(
            numero_destinos
        )

        grafo = construir_grafo(instancia)

        print(
            f"\nINSTANCIA: {numero_destinos} destinos",
            flush=True
        )

        print("-" * 60, flush=True)

        # Alternamos los algoritmos en cada réplica.
        for replica in range(1, numero_replicas + 1):

            semilla = SEMILLA_INICIAL + replica - 1

            for algoritmo in ALGORITMOS:

                contador += 1

                print(
                    f"[{contador}/{total}] "
                    f"{algoritmo} | "
                    f"Réplica {replica} | "
                    f"Semilla {semilla}",
                    flush=True
                )

                # Ejecutamos las mediciones de tiempo
                # y memoria de forma independiente.
                resultado = ejecutar_replica(
                    algoritmo,
                    instancia,
                    grafo,
                    replica=replica,
                    semilla=semilla,
                    tiempo_maximo=TIEMPO_MAXIMO_BB,
                    ancho_haz=ANCHO_HAZ,
                    iteraciones=ITERACIONES_MAXIMAS
                )

                # Conservamos el identificador común
                # del algoritmo utilizado.
                resultado["tecnica"] = algoritmo

                resultados.append(resultado)

                # Guardamos cada réplica individualmente.
                ruta = directorio / "replicas" / (
                    f"n{numero_destinos}_"
                    f"{algoritmo}_"
                    f"replica_{replica}.json"
                )

                guardar_json(resultado, ruta)

                print(
                    f"  Estado: {resultado['estado']} | "
                    f"Tiempo: "
                    f"{resultado['tiempo_ejecucion']:.4f} s | "
                    f"Memoria: "
                    f"{resultado['memoria_pico_mib']:.4f} MiB | "
                    f"Soluciones: "
                    f"{resultado['numero_soluciones']}",
                    flush=True
                )

    return resultados


# ============================================================
# 4. EVALUACIÓN DE LAS FRONTERAS DE PARETO
# ============================================================

def calcular_metricas_experimentales(resultados):
    """
    Calcula el hipervolumen y la diversidad utilizando
    límites comunes para cada tamaño de instancia.
    """

    limites_normalizacion = {}

    tamanos = sorted({
        resultado["numero_destinos"]
        for resultado in resultados
    })

    for numero_destinos in tamanos:

        # Seleccionamos todas las réplicas y algoritmos
        # correspondientes a una misma instancia.
        grupo = [
            resultado
            for resultado in resultados
            if resultado["numero_destinos"]
            == numero_destinos
        ]

        fronteras = [
            resultado["frontera"]
            for resultado in grupo
        ]

        # Calculamos los límites comunes de los objetivos.
        minimos, maximos = calcular_limites(
            fronteras
        )

        limites_normalizacion[numero_destinos] = {
            "minimos": minimos,
            "maximos": maximos,
            "punto_referencia": PUNTO_REFERENCIA
        }

        # Evaluamos cada frontera individualmente.
        for resultado in grupo:

            resultado["metricas"] = evaluar_frontera(
                resultado["frontera"],
                minimos,
                maximos
            )

    return limites_normalizacion


# ============================================================
# 5. GENERACIÓN DEL CSV DE RÉPLICAS
# ============================================================

def generar_filas_replicas(resultados):
    """Transforma los resultados en registros tabulares."""

    filas = []

    for resultado in resultados:

        frontera = resultado["frontera"]

        metricas = resultado["metricas"]

        filas.append({
            "numero_destinos": resultado["numero_destinos"],
            "algoritmo": resultado["tecnica"],
            "replica": resultado["replica"],
            "semilla": resultado["semilla"],
            "estado": resultado["estado"],
            "busqueda_completa": resultado["busqueda_completa"],

            "tiempo_segundos": resultado["tiempo_ejecucion"],

            "memoria_pico_bytes": resultado["memoria_pico_bytes"],
            "memoria_pico_mib": resultado["memoria_pico_mib"],

            "estado_medicion_memoria": (
                resultado["estado_medicion_memoria"]
            ),

            "soluciones_medicion_memoria": (
                resultado["soluciones_medicion_memoria"]
            ),

            "numero_soluciones": len(frontera),

            "distancia_minima": min(
                (
                    solucion["distancia_total"]
                    for solucion in frontera
                ),
                default=None
            ),

            "riesgo_minimo": min(
                (
                    solucion["riesgo_total"]
                    for solucion in frontera
                ),
                default=None
            ),

            "recargas_minimas": min(
                (
                    solucion["numero_recargas"]
                    for solucion in frontera
                ),
                default=None
            ),

            "hipervolumen": metricas["hipervolumen"],

            "hipervolumen_normalizado": (
                metricas["hipervolumen_normalizado"]
            ),

            "diversidad": metricas["diversidad"],

            "validacion_correcta": resultado[
                "validacion"
            ]["validacion_correcta"]
        })

    return filas


# ============================================================
# 6. RESUMEN ESTADÍSTICO
# ============================================================

def generar_resumen(resultados):
    """
    Agrupa las réplicas por algoritmo e instancia
    y calcula sus principales estadísticas.
    """

    resumen = []

    tamanos = sorted({
        resultado["numero_destinos"]
        for resultado in resultados
    })

    for numero_destinos in tamanos:

        for algoritmo in ALGORITMOS:

            grupo = [
                resultado
                for resultado in resultados
                if (
                    resultado["numero_destinos"]
                    == numero_destinos
                    and resultado["tecnica"]
                    == algoritmo
                )
            ]

            if not grupo:
                continue

            # Estadísticas temporales.
            tiempos = calcular_estadisticas([
                resultado["tiempo_ejecucion"]
                for resultado in grupo
            ])

            # Estadísticas de memoria.
            memoria = calcular_estadisticas([
                resultado["memoria_pico_mib"]
                for resultado in grupo
            ])

            # Estadísticas del hipervolumen.
            hipervolumen = calcular_estadisticas([
                resultado["metricas"][
                    "hipervolumen_normalizado"
                ]
                for resultado in grupo
            ])

            # Estadísticas de diversidad.
            diversidad = calcular_estadisticas([
                resultado["metricas"]["diversidad"]
                for resultado in grupo
            ])

            # Número de soluciones por réplica.
            soluciones = calcular_estadisticas([
                resultado["numero_soluciones"]
                for resultado in grupo
            ])

            resumen.append({
                "numero_destinos": numero_destinos,
                "algoritmo": algoritmo,
                "numero_replicas": len(grupo),

                "tiempo_medio_s": tiempos["media"],
                "tiempo_minimo_s": tiempos["minimo"],
                "tiempo_maximo_s": tiempos["maximo"],
                "tiempo_desviacion_s": (
                    tiempos["desviacion_estandar"]
                ),

                "memoria_pico_media_mib": memoria["media"],
                "memoria_pico_maxima_mib": memoria["maximo"],
                "memoria_desviacion_mib": (
                    memoria["desviacion_estandar"]
                ),

                "hipervolumen_medio": hipervolumen["media"],
                "hipervolumen_desviacion": (
                    hipervolumen["desviacion_estandar"]
                ),

                "diversidad_media": diversidad["media"],
                "diversidad_desviacion": (
                    diversidad["desviacion_estandar"]
                ),

                "numero_soluciones_medio": soluciones["media"],

                "ejecuciones_timeout": sum(
                    resultado["estado"] == "TIMEOUT"
                    for resultado in grupo
                ),

                "ejecuciones_sin_solucion": sum(
                    not resultado["frontera"]
                    for resultado in grupo
                ),

                "ejecuciones_validadas": sum(
                    resultado["validacion"][
                        "validacion_correcta"
                    ]
                    for resultado in grupo
                )
            })

    return resumen


# ============================================================
# 7. FRONTERAS DE PARETO ACUMULADAS
# ============================================================

def generar_fronteras_acumuladas(resultados):
    """
    Construye una frontera no dominada para cada
    algoritmo e instancia utilizando todas sus réplicas.
    """

    fronteras = {}

    for resultado in resultados:

        numero_destinos = str(
            resultado["numero_destinos"]
        )

        algoritmo = resultado["tecnica"]

        # Creamos la estructura si todavía no existe.
        if numero_destinos not in fronteras:
            fronteras[numero_destinos] = {}

        if algoritmo not in fronteras[numero_destinos]:
            fronteras[numero_destinos][algoritmo] = []

        frontera_acumulada = fronteras[
            numero_destinos
        ][algoritmo]

        # Reutilizamos las funciones de Pareto
        # desarrolladas en las fases anteriores.
        for solucion in resultado["frontera"]:

            actualizar_frontera(
                frontera_acumulada,
                solucion
            )

    # Ordenamos las soluciones para facilitar su análisis.
    for grupo in fronteras.values():

        for frontera in grupo.values():

            frontera.sort(
                key=lambda solucion: (
                    solucion["distancia_total"],
                    solucion["riesgo_total"],
                    solucion["numero_recargas"]
                )
            )

    return fronteras


# ============================================================
# 8. INFORMACIÓN DEL ENTORNO EXPERIMENTAL
# ============================================================

def obtener_configuracion(tamanos, numero_replicas):
    """Registra los parámetros y el entorno de ejecución."""

    return {
        "fecha": datetime.now().isoformat(),
        "sistema_operativo": platform.platform(),
        "procesador": platform.processor(),
        "version_python": sys.version,

        "instancias": tamanos,
        "algoritmos": list(ALGORITMOS),
        "numero_replicas": numero_replicas,

        "semillas": [
            SEMILLA_INICIAL + i
            for i in range(numero_replicas)
        ],

        "tiempo_maximo_bb": TIEMPO_MAXIMO_BB,
        "ancho_haz": ANCHO_HAZ,
        "iteraciones_maximas": ITERACIONES_MAXIMAS,

        "punto_referencia": PUNTO_REFERENCIA,

        "medicion_tiempo": "perf_counter",
        "medicion_memoria": "tracemalloc",
        "mediciones_independientes": True
    }


# ============================================================
# 9. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """Coordina el experimento completo."""

    parser = argparse.ArgumentParser(
        description="Experimentos de rutas de drones"
    )

    # Permitimos ejecutar una prueba reducida antes
    # de lanzar el experimento definitivo.
    parser.add_argument(
        "--destinos",
        nargs="+",
        type=int,
        choices=TAMANOS,
        default=TAMANOS
    )

    parser.add_argument(
        "--replicas",
        type=int,
        default=NUMERO_REPLICAS
    )

    parser.add_argument(
        "--salida",
        type=Path,
        default=DIRECTORIO_RESULTADOS
    )

    args = parser.parse_args()

    if args.replicas < 1:
        parser.error(
            "El número de réplicas debe ser positivo."
        )

    if len(set(args.destinos)) != len(args.destinos):
        parser.error(
            "No se pueden repetir tamaños de instancia."
        )

    # Evitamos mezclar resultados de distintos experimentos.
    if args.salida.exists() and any(args.salida.iterdir()):
        parser.error(
            "El directorio de salida no está vacío. "
            "Selecciona otro mediante --salida."
        )

    inicio = time.perf_counter()

    configuracion = obtener_configuracion(
        args.destinos,
        args.replicas
    )

    guardar_json(
        configuracion,
        args.salida / "configuracion_experimental.json"
    )

    # Ejecutamos todas las réplicas.
    resultados = ejecutar_experimentos(
        args.destinos,
        args.replicas,
        args.salida
    )

    # Calculamos las métricas con límites comunes.
    limites = calcular_metricas_experimentales(
        resultados
    )

    # Generamos los distintos formatos de resultados.
    filas = generar_filas_replicas(resultados)

    resumen = generar_resumen(resultados)

    fronteras = generar_fronteras_acumuladas(
        resultados
    )

    guardar_json(
        resultados,
        args.salida / "resultados_completos.json"
    )

    guardar_json(
        limites,
        args.salida / "limites_normalizacion.json"
    )

    guardar_json(
        fronteras,
        args.salida / "fronteras_pareto.json"
    )

    guardar_csv(
        filas,
        args.salida / "resultados_replicas.csv"
    )

    guardar_csv(
        resumen,
        args.salida / "resumen_experimental.csv"
    )

    # Registramos la duración total del experimento.
    configuracion["duracion_total_segundos"] = (
        time.perf_counter() - inicio
    )

    guardar_json(
        configuracion,
        args.salida / "configuracion_experimental.json"
    )

    print("\nEXPERIMENTO FINALIZADO")

    print(f"Réplicas ejecutadas: {len(resultados)}")

    print(
        f"Duración total: "
        f"{configuracion['duracion_total_segundos']:.2f} s"
    )

    print(f"Resultados guardados en: {args.salida}")


if __name__ == "__main__":
    main()
