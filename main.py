
import argparse
import json

from pathlib import Path

from integracion import (
    ejecutar_instancia,
    ALGORITMOS,
    TIEMPO_MAXIMO_BB,
    ANCHO_HAZ,
    SEMILLA,
    ITERACIONES_MAXIMAS
)


# ============================================================
# 1. PRESENTACIÓN DE RESULTADOS
# ============================================================

def mostrar_resultados(resultado):
    """
    Muestra un resumen de los resultados
    obtenidos por cada algoritmo.
    """

    print("\n" + "=" * 65)

    print("RESULTADOS DE LA PLANIFICACIÓN DE RUTAS")

    print("=" * 65)

    print(
        f"Destinos: {resultado['numero_destinos']}"
    )

    print(
        f"Zonas no-fly: {resultado['numero_zonas_no_fly']}"
    )

    print(
        f"Nodos: {resultado['numero_nodos']}"
    )

    print(
        f"Aristas: {resultado['numero_aristas']}"
    )

    print(
        f"Tiempo de construcción del grafo: "
        f"{resultado['tiempo_construccion_grafo']:.6f} s"
    )

    # Mostramos los resultados de cada algoritmo.
    for nombre, datos in resultado["resultados"].items():

        print("\n" + "-" * 65)

        print(f"ALGORITMO: {nombre}")

        print("-" * 65)

        print(f"Estado: {datos['estado']}")

        print(
            f"Tiempo de ejecución: "
            f"{datos['tiempo_ejecucion']:.6f} s"
        )

        print(
            f"Soluciones Pareto: "
            f"{datos['numero_soluciones']}"
        )

        print(
            f"Soluciones validadas: "
            f"{datos['validacion']['soluciones_validadas']}"
        )

        print(
            f"Validación correcta: "
            f"{datos['validacion']['validacion_correcta']}"
        )

        # Evitamos calcular mínimos si no se
        # ha encontrado ninguna solución.
        frontera = datos["frontera"]

        if not frontera:

            print("No se encontraron rutas factibles.")

            continue

        # Mostramos los mínimos de cada objetivo.
        distancia = min(
            s["distancia_total"]
            for s in frontera
        )

        riesgo = min(
            s["riesgo_total"]
            for s in frontera
        )

        recargas = min(
            s["numero_recargas"]
            for s in frontera
        )

        print(f"Distancia mínima: {distancia:.3f} km")

        print(f"Riesgo mínimo: {riesgo:.3f}")

        print(f"Recargas mínimas: {recargas}")


# ============================================================
# 2. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """
    Punto de entrada común del proyecto.

    Permite seleccionar una instancia JSON
    y ejecutar uno o todos los algoritmos.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Planificación multiobjetivo "
            "de rutas de drones"
        )
    )

    # Archivo JSON obligatorio.
    parser.add_argument(
        "instancia",
        type=Path,
        help="Ruta del archivo JSON"
    )

    # Algoritmo que se desea ejecutar.
    parser.add_argument(
        "--algoritmo",
        choices=("todos",) + ALGORITMOS,
        default="todos",
        help="Algoritmo que se desea ejecutar"
    )

    # Parámetro de Branch and Bound.
    parser.add_argument(
        "--tiempo",
        type=float,
        default=TIEMPO_MAXIMO_BB,
        help="Tiempo máximo de Branch and Bound"
    )

    # Parámetro de la heurística geométrica.
    parser.add_argument(
        "--ancho",
        type=int,
        default=ANCHO_HAZ,
        help="Ancho del haz de la heurística geométrica"
    )

    # Parámetros del recocido simulado.
    parser.add_argument(
        "--semilla",
        type=int,
        default=SEMILLA,
        help="Semilla del generador aleatorio"
    )

    parser.add_argument(
        "--iteraciones",
        type=int,
        default=ITERACIONES_MAXIMAS,
        help="Iteraciones máximas del recocido"
    )

    args = parser.parse_args()

    # Comprobamos los parámetros antes de ejecutar.
    if args.tiempo <= 0:

        parser.error(
            "El tiempo debe ser mayor que cero."
        )

    if args.ancho < 1:

        parser.error(
            "El ancho debe ser mayor que cero."
        )

    if args.iteraciones < 1:

        parser.error(
            "Las iteraciones deben ser mayores que cero."
        )

    # ========================================================
    # 3. CARGAR LA INSTANCIA
    # ========================================================

    with open(
        args.instancia,
        "r",
        encoding="utf-8"
    ) as archivo:

        instancia = json.load(archivo)

    print("PLANIFICACIÓN MULTIOBJETIVO DE DRONES")

    print(f"Instancia: {args.instancia}")

    print(f"Algoritmo seleccionado: {args.algoritmo}")

    print("Ejecutando algoritmos y validando resultados...")

    # ========================================================
    # 4. EJECUTAR LOS ALGORITMOS
    # ========================================================

    resultado = ejecutar_instancia(
        instancia,
        algoritmo=args.algoritmo,
        tiempo_maximo=args.tiempo,
        ancho_haz=args.ancho,
        semilla=args.semilla,
        iteraciones=args.iteraciones
    )

    mostrar_resultados(resultado)

    # ========================================================
    # 5. GUARDAR LOS RESULTADOS
    # ========================================================

    carpeta = Path("resultados/integracion")

    carpeta.mkdir(
        parents=True,
        exist_ok=True
    )

    nombre_archivo = (
        f"{args.instancia.stem}"
        f"_{args.algoritmo}"
        f"_semilla_{args.semilla}.json"
    )

    ruta_salida = carpeta / nombre_archivo

    with open(
        ruta_salida,
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            resultado,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 65)

    print(
        f"Resultados guardados en: "
        f"{ruta_salida.resolve()}"
    )


# Ejecutamos el programa únicamente cuando
# este archivo se lanza directamente.
if __name__ == "__main__":

    main()
