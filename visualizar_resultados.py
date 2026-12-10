
"""
Visualización de los resultados experimentales de
planificación multiobjetivo de rutas de drones.

Genera gráficas comparativas a partir de los
resultados obtenidos durante la experimentación.
"""

import csv
import json

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter


# ============================================================
# 1. CONFIGURACIÓN GENERAL
# ============================================================

ARCHIVO_RESUMEN = Path(
    "resultados/experimentos/resumen_experimental.csv"
)

ARCHIVO_PARETO = Path(
    "resultados/experimentos/fronteras_pareto.json"
)

DIRECTORIO_GRAFICAS = Path(
    "graficas/resultados"
)

# Identificadores, nombres y estilos de los algoritmos.
# Mantendremos estos estilos en todas las gráficas.
ALGORITMOS = {
    "exact_bb": {
        "nombre": "Branch & Bound",
        "color": "#2563EB",
        "marcador": "o"
    },
    "geo_heuristic": {
        "nombre": "Heurística geométrica",
        "color": "#16A34A",
        "marcador": "s"
    },
    "metaheuristic": {
        "nombre": "Recocido simulado",
        "color": "#EA580C",
        "marcador": "^"
    }
}


# ============================================================
# 2. CARGA DE LOS RESULTADOS
# ============================================================

def cargar_resultados():
    """
    Lee el resumen experimental generado en la fase 8.
    No requiere Excel ni otras librerías externas.
    """

    with open(
        ARCHIVO_RESUMEN,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as archivo:

        lector = csv.DictReader(
            archivo,
            delimiter=";"
        )

        return list(lector)


def obtener_resultados_algoritmo(resultados, algoritmo):
    """
    Selecciona los registros de un algoritmo y los
    ordena por número de destinos.
    """

    registros = [
        fila
        for fila in resultados
        if fila["algoritmo"] == algoritmo
    ]

    return sorted(
        registros,
        key=lambda fila: int(fila["numero_destinos"])
    )


# ============================================================
# 3. GUARDADO DE LAS GRÁFICAS
# ============================================================

def guardar_grafica(figura, nombre):
    """
    Guarda una gráfica en formato PNG y SVG.
    """

    DIRECTORIO_GRAFICAS.mkdir(
        parents=True,
        exist_ok=True
    )

    figura.tight_layout()

    # PNG de alta resolución para el informe.
    figura.savefig(
        DIRECTORIO_GRAFICAS / f"{nombre}.png",
        dpi=300,
        bbox_inches="tight"
    )

    # SVG vectorial para conservar la calidad.
    figura.savefig(
        DIRECTORIO_GRAFICAS / f"{nombre}.svg",
        bbox_inches="tight"
    )

    print(f"Gráfica generada: {nombre}")

    # Liberamos los recursos de la figura.
    plt.close(figura)


# ============================================================
# 4. GRÁFICA DE TIEMPOS DE EJECUCIÓN
# ============================================================

def graficar_tiempos(resultados):
    """
    Compara el tiempo medio de ejecución de los
    tres algoritmos utilizando una escala logarítmica.
    """

    figura, eje = plt.subplots(figsize=(8, 5))

    hay_timeout = False

    for algoritmo, estilo in ALGORITMOS.items():

        registros = obtener_resultados_algoritmo(
            resultados,
            algoritmo
        )

        # Extraemos los tamaños de las instancias.
        destinos = [
            int(fila["numero_destinos"])
            for fila in registros
        ]

        # Extraemos los tiempos medios.
        tiempos = [
            float(fila["tiempo_medio_s"])
            for fila in registros
        ]

        # Extraemos las desviaciones estándar.
        desviaciones = [
            float(fila["tiempo_desviacion_s"])
            for fila in registros
        ]

        # Representamos los tiempos y su variabilidad.
        eje.errorbar(
            destinos,
            tiempos,
            yerr=desviaciones,
            label=estilo["nombre"],
            color=estilo["color"],
            marker=estilo["marcador"],
            linewidth=1.8,
            markersize=6,
            capsize=4
        )

        # Identificamos las combinaciones en las que
        # alguna réplica alcanzó el límite temporal.
        for fila in registros:

            if int(fila["ejecuciones_timeout"]) > 0:

                hay_timeout = True

                eje.scatter(
                    int(fila["numero_destinos"]),
                    float(fila["tiempo_medio_s"]),
                    marker="x",
                    color="black",
                    s=90,
                    zorder=5
                )

    # Añadimos el significado del símbolo de timeout.
    if hay_timeout:

        eje.scatter(
            [],
            [],
            marker="x",
            color="black",
            label="Límite temporal alcanzado"
        )

    # Mantenemos la escala logarítmica.
    eje.set_yscale("log")

    # Mostramos los segundos sin notación científica.
    eje.yaxis.set_major_locator(
        FixedLocator([2, 3, 4, 6, 10, 20, 30])
    )

    eje.yaxis.set_major_formatter(
        FuncFormatter(lambda valor, posicion: f"{valor:g}")
    )

    # Ocultamos las etiquetas secundarias.
    eje.yaxis.set_minor_formatter(NullFormatter())

    eje.set_title("Tiempo medio de ejecución")
    eje.set_xlabel("Número de destinos (N)")
    eje.set_ylabel("Tiempo de ejecución (s)")

    eje.set_xticks(
        sorted({
            int(fila["numero_destinos"])
            for fila in resultados
        })
    )

    eje.grid(
        True,
        which="both",
        linestyle="--",
        alpha=0.3
    )

    eje.legend()

    guardar_grafica(
        figura,
        "01_tiempo_ejecucion"
    )


# ============================================================
# 5. GRÁFICA DEL HIPERVOLUMEN DOMINADO
# ============================================================

def graficar_hipervolumen(resultados):
    """
    Compara el hipervolumen normalizado medio de las
    fronteras de Pareto obtenidas por los tres algoritmos.
    """

    figura, eje = plt.subplots(figsize=(8, 5))

    # Obtenemos los tamaños de las instancias.
    destinos = sorted({
        int(fila["numero_destinos"])
        for fila in resultados
    })

    # Posiciones de los grupos de barras.
    posiciones = list(range(len(destinos)))

    # Anchura de cada barra.
    ancho = 0.25

    for indice, (algoritmo, estilo) in enumerate(
        ALGORITMOS.items()
    ):

        registros = obtener_resultados_algoritmo(
            resultados,
            algoritmo
        )

        # Extraemos el hipervolumen medio.
        valores = [
            float(fila["hipervolumen_medio"])
            for fila in registros
        ]

        # Extraemos la desviación estándar.
        desviaciones = [
            float(fila["hipervolumen_desviacion"])
            for fila in registros
        ]

        # Desplazamos las barras para que aparezcan
        # agrupadas sin superponerse.
        desplazamiento = (indice - 1) * ancho

        posiciones_barras = [
            posicion + desplazamiento
            for posicion in posiciones
        ]

        # Representamos las barras y su variabilidad.
        eje.bar(
            posiciones_barras,
            valores,
            width=ancho,
            yerr=desviaciones,
            capsize=4,
            color=estilo["color"],
            label=estilo["nombre"],
            edgecolor="black",
            linewidth=0.5
        )

    # Configuramos los títulos y los ejes.
    eje.set_title("Hipervolumen dominado medio")
    eje.set_xlabel("Número de destinos (N)")
    eje.set_ylabel("Hipervolumen normalizado")

    # Asociamos cada grupo con su tamaño de instancia.
    eje.set_xticks(posiciones)
    eje.set_xticklabels(destinos)

    # El hipervolumen normalizado está entre 0 y 1.
    # Dejamos espacio para las barras de error.
    eje.set_ylim(bottom=0)

    # Añadimos una referencia al máximo normalizado.
    eje.axhline(
        y=1,
        color="gray",
        linestyle="--",
        linewidth=1,
        alpha=0.6
    )

    # Añadimos una cuadrícula horizontal.
    eje.set_axisbelow(True)

    eje.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    eje.legend()

    guardar_grafica(
        figura,
        "02_hipervolumen"
    )


# ============================================================
# 6. GRÁFICA DE DIVERSIDAD DE SOLUCIONES
# ============================================================

def graficar_diversidad(resultados):
    """
    Compara la diversidad media de las fronteras
    de Pareto obtenidas por los tres algoritmos.
    """

    figura, eje = plt.subplots(figsize=(8, 5))

    # Obtenemos los tamaños de las instancias.
    destinos = sorted({
        int(fila["numero_destinos"])
        for fila in resultados
    })

    # Establecemos las posiciones y anchura de las barras.
    posiciones = list(range(len(destinos)))
    ancho = 0.25

    for indice, (algoritmo, estilo) in enumerate(
        ALGORITMOS.items()
    ):

        registros = obtener_resultados_algoritmo(
            resultados,
            algoritmo
        )

        # Extraemos los valores medios de diversidad.
        valores = [
            float(fila["diversidad_media"])
            for fila in registros
        ]

        # Extraemos las desviaciones estándar.
        desviaciones = [
            float(fila["diversidad_desviacion"])
            for fila in registros
        ]

        # Calculamos la posición de cada barra.
        desplazamiento = (indice - 1) * ancho

        posiciones_barras = [
            posicion + desplazamiento
            for posicion in posiciones
        ]

        # Representamos la diversidad y su variabilidad.
        eje.bar(
            posiciones_barras,
            valores,
            width=ancho,
            yerr=desviaciones,
            capsize=4,
            color=estilo["color"],
            label=estilo["nombre"],
            edgecolor="black",
            linewidth=0.5
        )

        # Identificamos los valores iguales a cero
        # para distinguirlos de posibles datos ausentes.
        for posicion, valor in zip(
            posiciones_barras,
            valores
        ):

            if valor == 0:

                eje.annotate(
                    "0",
                    xy=(posicion, valor),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                    fontsize=9
                )

    # Configuramos los títulos y los ejes.
    eje.set_title("Diversidad media de soluciones")
    eje.set_xlabel("Número de destinos (N)")
    eje.set_ylabel("Distancia euclídea media")

    eje.set_xticks(posiciones)
    eje.set_xticklabels(destinos)

    # La diversidad no puede ser negativa.
    eje.set_ylim(bottom=0)

    # Añadimos una cuadrícula horizontal.
    eje.set_axisbelow(True)

    eje.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    eje.legend()

    guardar_grafica(
        figura,
        "03_diversidad"
    )


# ============================================================
# 7. GRÁFICA DE MEMORIA PICO
# ============================================================

def graficar_memoria(resultados):
    """
    Compara la memoria pico media de los tres
    algoritmos utilizando una escala logarítmica.
    """

    figura, eje = plt.subplots(figsize=(8, 5))

    # Obtenemos los tamaños de las instancias.
    destinos = sorted({
        int(fila["numero_destinos"])
        for fila in resultados
    })

    # Establecemos las posiciones de las barras.
    posiciones = list(range(len(destinos)))
    ancho = 0.25

    for indice, (algoritmo, estilo) in enumerate(
        ALGORITMOS.items()
    ):

        registros = obtener_resultados_algoritmo(
            resultados,
            algoritmo
        )

        # Extraemos la memoria pico media en MiB.
        valores = [
            float(fila["memoria_pico_media_mib"])
            for fila in registros
        ]

        # Extraemos las desviaciones estándar.
        desviaciones = [
            float(fila["memoria_desviacion_mib"])
            for fila in registros
        ]

        # Calculamos las posiciones de las barras.
        desplazamiento = (indice - 1) * ancho

        posiciones_barras = [
            posicion + desplazamiento
            for posicion in posiciones
        ]

        # Representamos la memoria y su variabilidad.
        eje.bar(
            posiciones_barras,
            valores,
            width=ancho,
            yerr=desviaciones,
            capsize=4,
            color=estilo["color"],
            label=estilo["nombre"],
            edgecolor="black",
            linewidth=0.5
        )

    # Utilizamos una escala logarítmica debido
    # a las diferencias de magnitud entre algoritmos.
    eje.set_yscale("log")

    # Mostramos los valores sin notación científica.
    eje.yaxis.set_major_locator(
        FixedLocator([0.01, 0.05, 0.1, 0.5, 1, 5, 10, 20])
    )

    eje.yaxis.set_major_formatter(
        FuncFormatter(
            lambda valor, posicion: f"{valor:g}"
        )
    )

    eje.yaxis.set_minor_formatter(NullFormatter())

    # Configuramos los títulos y los ejes.
    eje.set_title("Memoria pico media")
    eje.set_xlabel("Número de destinos (N)")
    eje.set_ylabel("Memoria pico (MiB)")

    eje.set_xticks(posiciones)
    eje.set_xticklabels(destinos)

    # Añadimos una cuadrícula horizontal.
    eje.set_axisbelow(True)

    eje.grid(
        axis="y",
        which="both",
        linestyle="--",
        alpha=0.3
    )

    eje.legend()

    guardar_grafica(
        figura,
        "04_memoria"
    )



# ============================================================
# 8. GRÁFICAS DE LAS FRONTERAS DE PARETO
# ============================================================

def graficar_fronteras_pareto():
    """
    Representa las fronteras acumuladas de Pareto
    para cada tamaño de instancia.

    La posición representa la distancia y el riesgo,
    mientras que el tamaño indica las recargas.
    """

    # Cargamos las fronteras acumuladas.
    with open(
        ARCHIVO_PARETO,
        "r",
        encoding="utf-8"
    ) as archivo:

        fronteras = json.load(archivo)

    # Generamos una gráfica por tamaño de instancia.
    for numero_destinos in sorted(
        fronteras,
        key=int
    ):

        # Creamos una figura con dos áreas:
        # una para la gráfica y otra para las leyendas.
        figura, (eje, eje_leyendas) = plt.subplots(
            2,
            1,
            figsize=(10, 6),
            gridspec_kw={
                "height_ratios": [4, 1]
            }
        )

        grupo = fronteras[numero_destinos]

        # Almacenamos los distintos números de recargas.
        recargas_presentes = set()

        for algoritmo, estilo in ALGORITMOS.items():

            # Recuperamos la frontera del algoritmo.
            soluciones = grupo.get(algoritmo, [])

            if not soluciones:
                continue

            # Extraemos los tres objetivos.
            distancias = [
                solucion["distancia_total"]
                for solucion in soluciones
            ]

            riesgos = [
                solucion["riesgo_total"]
                for solucion in soluciones
            ]

            recargas = [
                solucion["numero_recargas"]
                for solucion in soluciones
            ]

            recargas_presentes.update(recargas)

            # El tamaño representa el número de recargas.
            tamanos = [
                60 + 50 * numero
                for numero in recargas
            ]

            # Representamos las soluciones mediante
            # marcadores sin relleno.
            eje.scatter(
                distancias,
                riesgos,
                s=tamanos,
                marker=estilo["marcador"],
                facecolors="none",
                edgecolors=estilo["color"],
                linewidths=1.8,
                label=estilo["nombre"]
            )

        # Configuramos los títulos y los ejes.
        eje.set_title(
            f"Fronteras de Pareto - N = {numero_destinos}"
        )

        eje.set_xlabel("Distancia total (km)")
        eje.set_ylabel("Riesgo acumulado")

        # Añadimos una cuadrícula.
        eje.grid(
            True,
            linestyle="--",
            alpha=0.3
        )

        # Añadimos un margen alrededor de los puntos.
        eje.margins(0.10)

        # Ocultamos los ejes del área de leyendas.
        eje_leyendas.axis("off")

                # ----------------------------------------------------
        # PRIMERA LEYENDA: ALGORITMOS
        # ----------------------------------------------------

        # Recuperamos los marcadores y nombres originales.
        elementos, etiquetas = eje.get_legend_handles_labels()

        # Colocamos la leyenda en la parte inferior izquierda.
        leyenda_algoritmos = eje_leyendas.legend(
            handles=elementos,
            labels=etiquetas,
            title="Algoritmos",
            loc="center left",
            bbox_to_anchor=(0.02, 0.5),
            ncol=1,
            fontsize=9,
            title_fontsize=10
        )

        # Conservamos la primera leyenda.
        eje_leyendas.add_artist(leyenda_algoritmos)

        # ----------------------------------------------------
        # SEGUNDA LEYENDA: NÚMERO DE RECARGAS
        # ----------------------------------------------------

        elementos_recargas = []

        # Creamos un marcador por cada número de recargas.
        for numero in sorted(recargas_presentes):

            elemento = eje_leyendas.scatter(
                [],
                [],
                s=60 + 50 * numero,
                marker="o",
                facecolors="none",
                edgecolors="gray",
                label=str(numero)
            )

            elementos_recargas.append(elemento)

        # Colocamos la segunda leyenda en la parte
        # inferior derecha, separada de la primera.
        if elementos_recargas:

            eje_leyendas.legend(
                handles=elementos_recargas,
                title="Recargas",
                loc="center right",
                bbox_to_anchor=(0.98, 0.5),
                ncol=min(len(elementos_recargas), 5),
                fontsize=9,
                title_fontsize=10
            )

        # Ajustamos la distribución de la figura.
        figura.tight_layout()

        # Guardamos las imágenes en su ubicación habitual.
        guardar_grafica(
            figura,
            f"05_pareto_{numero_destinos}"
        )

# ============================================================
# 9. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """Carga los resultados y genera las gráficas."""

    resultados = cargar_resultados()

    print(f"Registros cargados: {len(resultados)}")

    # Gráficas estadísticas.
    graficar_tiempos(resultados)
    graficar_hipervolumen(resultados)
    graficar_diversidad(resultados)
    graficar_memoria(resultados)

    # Fronteras de Pareto.
    graficar_fronteras_pareto()

    print("Visualización finalizada.")


if __name__ == "__main__":
    main()
