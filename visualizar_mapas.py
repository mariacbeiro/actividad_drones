
"""
Representación gráfica de las instancias del problema
de planificación multiobjetivo de rutas de drones.

Este programa lee los archivos JSON generados previamente
y representa sus elementos mediante Matplotlib.

Los mapas se guardan en formato PNG y SVG para permitir
su posterior incorporación a la memoria técnica.
"""

import json

from pathlib import Path

import matplotlib.pyplot as plt

from matplotlib.patches import Polygon

from configuracion import TAMANOS_INSTANCIAS


# ============================================================
# 1. CONFIGURACIÓN DE DIRECTORIOS
# ============================================================

# Carpeta principal del proyecto.
DIRECTORIO_PROYECTO = Path(__file__).resolve().parent

# Carpeta que contiene las instancias JSON.
DIRECTORIO_DATASETS = DIRECTORIO_PROYECTO / "datasets"

# Carpeta donde se guardarán los mapas generados.
DIRECTORIO_MAPAS = DIRECTORIO_PROYECTO / "graficas" / "mapas"


# ============================================================
# 2. CONFIGURACIÓN DE COLORES
# ============================================================

# Utilizamos los mismos colores para todos los mapas.
# Esto facilitará la comparación visual de los resultados.
COLOR_HUB = "#7C3AED"
COLOR_DESTINOS = "#2563EB"
COLOR_RECARGAS = "#EAB308"
COLOR_NO_FLY = "#DC2626"


# ============================================================
# 3. CARGA DE UNA INSTANCIA JSON
# ============================================================

def cargar_instancia(ruta_archivo):
    """
    Lee un archivo JSON y devuelve su contenido
    como un diccionario de Python.

    Parámetros:
        ruta_archivo: ubicación del archivo JSON.

    Devuelve:
        Diccionario con los datos de la instancia.
    """

    with open(ruta_archivo, "r", encoding="utf-8") as archivo:
        instancia = json.load(archivo)

    return instancia


# ============================================================
# 4. REPRESENTACIÓN DE LAS ZONAS NO-FLY
# ============================================================

def dibujar_zonas_no_fly(ax, zonas):
    """
    Dibuja los polígonos que representan las zonas
    de vuelo prohibido.

    Parámetros:
        ax: ejes de Matplotlib sobre los que dibujar.
        zonas: lista de zonas no-fly de la instancia.
    """

    for i, zona in enumerate(zonas):

        vertices = zona["vertices"]

        # Creamos el polígono a partir de sus vértices.
        # closed=True une el último vértice con el primero.
        poligono = Polygon(
            vertices,
            closed=True,
            facecolor=COLOR_NO_FLY,
            edgecolor=COLOR_NO_FLY,
            alpha=0.25,
            linewidth=1.5,
            linestyle="--",
            label="Zona no-fly" if i == 0 else None,
            zorder=2
        )

        # Añadimos el polígono al mapa.
        ax.add_patch(poligono)

        # Calculamos la posición media de los vértices
        # para situar la etiqueta identificativa.
        centro_x = sum(
            punto[0] for punto in vertices
        ) / len(vertices)

        centro_y = sum(
            punto[1] for punto in vertices
        ) / len(vertices)

        # Escribimos el identificador de la zona.
        ax.text(
            centro_x,
            centro_y,
            zona["id"],
            color=COLOR_NO_FLY,
            fontsize=10,
            fontweight="bold",
            ha="center",
            va="center",
            zorder=3
        )


# ============================================================
# 5. REPRESENTACIÓN DEL HUB
# ============================================================

def dibujar_hub(ax, hub):
    """
    Representa el punto de salida y llegada del dron
    mediante un cuadrado de color morado.
    """

    x, y = hub["coordenadas"]

    ax.scatter(
        x,
        y,
        color=COLOR_HUB,
        marker="s",
        s=140,
        edgecolors="black",
        linewidths=0.8,
        label="Hub central",
        zorder=5
    )

    # Situamos la etiqueta ligeramente desplazada
    # para evitar que quede encima del marcador.
    ax.annotate(
        hub["id"],
        (x, y),
        xytext=(7, 7),
        textcoords="offset points",
        fontsize=10,
        fontweight="bold",
        zorder=6
    )


# ============================================================
# 6. REPRESENTACIÓN DE LOS DESTINOS
# ============================================================

def dibujar_destinos(ax, destinos):
    """
    Representa los destinos mediante círculos azules
    y añade sus identificadores al mapa.
    """

    # Separamos las coordenadas X e Y de los destinos
    # para poder representarlos en una única operación.
    coordenadas_x = [
        destino["coordenadas"][0]
        for destino in destinos
    ]

    coordenadas_y = [
        destino["coordenadas"][1]
        for destino in destinos
    ]

    ax.scatter(
        coordenadas_x,
        coordenadas_y,
        color=COLOR_DESTINOS,
        marker="o",
        s=65,
        edgecolors="black",
        linewidths=0.5,
        label="Destino de entrega",
        zorder=4
    )

    # Añadimos el identificador de cada destino.
    for destino in destinos:

        x, y = destino["coordenadas"]

        ax.annotate(
            destino["id"],
            (x, y),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
            zorder=6
        )


# ============================================================
# 7. REPRESENTACIÓN DE LAS ESTACIONES DE RECARGA
# ============================================================

def dibujar_estaciones(ax, estaciones):
    """
    Representa las estaciones de recarga mediante
    rombos amarillos.
    """

    coordenadas_x = [
        estacion["coordenadas"][0]
        for estacion in estaciones
    ]

    coordenadas_y = [
        estacion["coordenadas"][1]
        for estacion in estaciones
    ]

    ax.scatter(
        coordenadas_x,
        coordenadas_y,
        color=COLOR_RECARGAS,
        marker="D",
        s=110,
        edgecolors="black",
        linewidths=0.8,
        label="Estación de recarga",
        zorder=5
    )

    # Añadimos el identificador de cada estación.
    for estacion in estaciones:

        x, y = estacion["coordenadas"]

        ax.annotate(
            estacion["id"],
            (x, y),
            xytext=(7, 7),
            textcoords="offset points",
            fontsize=9,
            fontweight="bold",
            zorder=6
        )


# ============================================================
# 8. CONFIGURACIÓN VISUAL DEL MAPA
# ============================================================

def configurar_mapa(ax, instancia):
    """
    Configura las dimensiones, los ejes, la cuadrícula,
    el título y la leyenda del mapa.
    """

    ancho = instancia["mapa"]["ancho"]
    alto = instancia["mapa"]["alto"]

    numero_destinos = instancia["numero_destinos"]

    # Establecemos los límites reales de la ciudad.
    ax.set_xlim(0, ancho)
    ax.set_ylim(0, alto)

    # Ambos ejes deben tener la misma escala.
    # Un kilómetro en X debe medir visualmente lo mismo
    # que un kilómetro en Y.
    ax.set_aspect("equal", adjustable="box")

    # Establecemos las etiquetas de los ejes.
    ax.set_xlabel("Coordenada X (km)", fontsize=11)
    ax.set_ylabel("Coordenada Y (km)", fontsize=11)

    # Mostramos una marca por cada kilómetro.
    ax.set_xticks(range(int(ancho) + 1))
    ax.set_yticks(range(int(alto) + 1))

    # Dibujamos una cuadrícula de fondo.
    ax.grid(
        True,
        linestyle="--",
        linewidth=0.5,
        alpha=0.4
    )

    # Colocamos la cuadrícula detrás de los elementos.
    ax.set_axisbelow(True)

    # Título identificativo de la instancia.
    ax.set_title(
        f"Mapa de simulación: {numero_destinos} destinos",
        fontsize=14,
        fontweight="bold",
        pad=15
    )

    # Colocamos la leyenda debajo del mapa para evitar
    # que tape destinos o zonas prohibidas.
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=2,
        fontsize=9,
        frameon=True
    )


# ============================================================
# 9. GENERACIÓN Y EXPORTACIÓN DE UN MAPA
# ============================================================

def generar_mapa(instancia, mostrar=False):
    """
    Genera la representación gráfica completa de una
    instancia y la guarda en formato PNG y SVG.

    Parámetros:
        instancia: diccionario con los datos del mapa.
        mostrar: indica si debe abrirse una ventana
                 con la representación gráfica.
    """

    # Creamos la carpeta de salida si no existe.
    DIRECTORIO_MAPAS.mkdir(
        parents=True,
        exist_ok=True
    )

    # Creamos una figura y sus ejes.
    fig, ax = plt.subplots(figsize=(9, 9))

    # Dibujamos todos los elementos de la instancia.
    dibujar_zonas_no_fly(
        ax, instancia["zonas_no_fly"]
    )

    dibujar_hub(
        ax, instancia["hub"]
    )

    dibujar_destinos(
        ax, instancia["destinos"]
    )

    dibujar_estaciones(
        ax, instancia["estaciones_recarga"]
    )

    # Aplicamos la configuración visual.
    configurar_mapa(ax, instancia)

    # Ajustamos los márgenes de la figura.
    fig.tight_layout()

    # Construimos el nombre de los archivos de salida.
    nombre = f"mapa_{instancia['numero_destinos']}"

    ruta_png = DIRECTORIO_MAPAS / f"{nombre}.png"
    ruta_svg = DIRECTORIO_MAPAS / f"{nombre}.svg"

    # Guardamos una imagen PNG de alta resolución.
    fig.savefig(
        ruta_png,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    # Guardamos también una versión vectorial SVG.
    # Puede ampliarse sin perder calidad.
    fig.savefig(
        ruta_svg,
        bbox_inches="tight",
        facecolor="white"
    )

    print(f"Mapa generado: {nombre}")
    print(f"  PNG: {ruta_png.name}")
    print(f"  SVG: {ruta_svg.name}")

    # Opcionalmente mostramos la figura en pantalla.
    if mostrar:
        plt.show()

    # Cerramos la figura para liberar memoria.
    plt.close(fig)


# ============================================================
# 10. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """
    Carga las cuatro instancias JSON y genera
    automáticamente sus representaciones gráficas.
    """

    print("GENERACIÓN DE MAPAS")
    print("=" * 50)

    for numero_destinos in TAMANOS_INSTANCIAS:

        # Localizamos el archivo JSON correspondiente.
        ruta_archivo = (
            DIRECTORIO_DATASETS
            / f"instancia_{numero_destinos}.json"
        )

        # Comprobamos que el archivo existe.
        if not ruta_archivo.exists():
            raise FileNotFoundError(
                f"No se encuentra {ruta_archivo.name}"
            )

        # Cargamos los datos de la instancia.
        instancia = cargar_instancia(ruta_archivo)

        # Generamos y guardamos su representación gráfica.
        generar_mapa(instancia)

        print("-" * 50)

    print("Todos los mapas se han generado correctamente.")


# Ejecutamos el programa únicamente cuando se lanza
# directamente desde la terminal.
if __name__ == "__main__":
    main()
