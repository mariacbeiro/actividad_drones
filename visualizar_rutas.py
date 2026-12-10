
"""
Representación de las rutas obtenidas durante
los experimentos de planificación de drones.

Selecciona la solución de menor distancia de
cada frontera de Pareto y valida su viabilidad
antes de representarla sobre el mapa.
"""

import json

from pathlib import Path

import matplotlib.pyplot as plt

from matplotlib.patches import Polygon

from grafo import construir_grafo
from validar_datasets import validar_ruta

from visualizar_resultados import ALGORITMOS


# ============================================================
# 1. CONFIGURACIÓN GENERAL
# ============================================================

DIRECTORIO_DATASETS = Path("datasets")

ARCHIVO_PARETO = Path(
    "resultados/experimentos/fronteras_pareto.json"
)

DIRECTORIO_RUTAS = Path("graficas/rutas")


# ============================================================
# 2. CARGA DE ARCHIVOS
# ============================================================

def cargar_json(ruta):
    """Carga un archivo JSON."""

    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


# ============================================================
# 3. SELECCIÓN DE LA RUTA
# ============================================================

def seleccionar_solucion(frontera):
    """
    Selecciona la solución de menor distancia.

    En caso de empate, prioriza el menor riesgo
    y posteriormente el menor número de recargas.
    """

    return min(
        frontera,
        key=lambda solucion: (
            solucion["distancia_total"],
            solucion["riesgo_total"],
            solucion["numero_recargas"]
        )
    )


# ============================================================
# 4. REPRESENTACIÓN DEL MAPA
# ============================================================

def dibujar_mapa(instancia, solucion, algoritmo):
    """
    Representa los destinos, las estaciones,
    las zonas no-fly y la ruta seleccionada.
    """

    figura, eje = plt.subplots(figsize=(9, 8))

    # Recuperamos los elementos de la instancia.
    hub = instancia["hub"]
    destinos = instancia["destinos"]
    estaciones = instancia["estaciones_recarga"]
    zonas = instancia["zonas_no_fly"]

    # Creamos un diccionario para localizar cada nodo.
    coordenadas = {
        nodo["id"]: nodo["coordenadas"]
        for nodo in [hub] + destinos + estaciones
    }

    # --------------------------------------------------------
    # Zonas de vuelo prohibido
    # --------------------------------------------------------

    for indice, zona in enumerate(zonas):

        poligono = Polygon(
            zona["vertices"],
            closed=True,
            facecolor="#FCA5A5",
            edgecolor="#DC2626",
            alpha=0.5,
            hatch="//",
            label="Zona no-fly" if indice == 0 else None,
            zorder=1
        )

        eje.add_patch(poligono)

    # --------------------------------------------------------
    # Ruta del dron
    # --------------------------------------------------------

    ruta = solucion["ruta"]

    puntos_ruta = [
        coordenadas[nodo]
        for nodo in ruta
    ]

    estilo = ALGORITMOS[algoritmo]

    # Dibujamos los segmentos reales de la ruta.
    eje.plot(
        [punto[0] for punto in puntos_ruta],
        [punto[1] for punto in puntos_ruta],
        color=estilo["color"],
        linewidth=1.6,
        alpha=0.85,
        label="Ruta del dron",
        zorder=2
    )

    # Añadimos flechas para indicar el sentido
    # de desplazamiento de cada tramo.
    for origen, destino in zip(
        puntos_ruta,
        puntos_ruta[1:]
    ):

        # Calculamos dos puntos intermedios del segmento.
        inicio = (
            origen[0] + 0.40 * (destino[0] - origen[0]),
            origen[1] + 0.40 * (destino[1] - origen[1])
        )

        fin = (
            origen[0] + 0.60 * (destino[0] - origen[0]),
            origen[1] + 0.60 * (destino[1] - origen[1])
        )

        eje.annotate(
            "",
            xy=fin,
            xytext=inicio,
            arrowprops={
                "arrowstyle": "->",
                "color": estilo["color"],
                "lw": 1.4
            },
            zorder=3
        )

    # --------------------------------------------------------
    # Destinos de entrega
    # --------------------------------------------------------

    eje.scatter(
        [nodo["coordenadas"][0] for nodo in destinos],
        [nodo["coordenadas"][1] for nodo in destinos],
        color="#374151",
        edgecolors="white",
        s=45,
        label="Destino",
        zorder=4
    )

    # --------------------------------------------------------
    # Estaciones de recarga
    # --------------------------------------------------------

    eje.scatter(
        [nodo["coordenadas"][0] for nodo in estaciones],
        [nodo["coordenadas"][1] for nodo in estaciones],
        marker="s",
        color="#16A34A",
        edgecolors="black",
        s=90,
        label="Estación de recarga",
        zorder=5
    )

    # --------------------------------------------------------
    # Hub central
    # --------------------------------------------------------

    eje.scatter(
        hub["coordenadas"][0],
        hub["coordenadas"][1],
        marker="*",
        color="#F59E0B",
        edgecolors="black",
        s=220,
        label="Hub central",
        zorder=6
    )

    # Identificamos todos los nodos mediante su ID.
    for identificador, punto in coordenadas.items():

        eje.annotate(
            identificador,
            xy=punto,
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
            zorder=7
        )

    # --------------------------------------------------------
    # Configuración de la representación
    # --------------------------------------------------------

    numero_destinos = len(destinos)

    eje.set_title(
        f"{estilo['nombre']} - N = {numero_destinos}\n"
        f"Distancia: {solucion['distancia_total']:.2f} km | "
        f"Riesgo: {solucion['riesgo_total']:.2f} | "
        f"Recargas: {solucion['numero_recargas']}",
        fontsize=11
    )

    eje.set_xlabel("Coordenada X (km)")
    eje.set_ylabel("Coordenada Y (km)")

    # Mantenemos la misma escala espacial en ambos
    # ejes para no deformar las rutas ni los polígonos.
    eje.set_aspect("equal", adjustable="box")

    eje.autoscale_view()
    eje.margins(0.10)

    eje.grid(
        True,
        linestyle="--",
        alpha=0.3
    )

    # Colocamos la leyenda fuera del mapa.
    eje.legend(
        loc="upper left",
        bbox_to_anchor=(1.02, 1)
    )

    return figura


# ============================================================
# 5. GUARDADO DE LOS MAPAS
# ============================================================

def guardar_mapa(figura, nombre):
    """Guarda el mapa en PNG y SVG."""

    DIRECTORIO_RUTAS.mkdir(
        parents=True,
        exist_ok=True
    )

    figura.tight_layout()

    figura.savefig(
        DIRECTORIO_RUTAS / f"{nombre}.png",
        dpi=300,
        bbox_inches="tight"
    )

    figura.savefig(
        DIRECTORIO_RUTAS / f"{nombre}.svg",
        bbox_inches="tight"
    )

    plt.close(figura)


# ============================================================
# 6. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """Valida las rutas y genera sus representaciones."""

    fronteras = cargar_json(ARCHIVO_PARETO)

    mapas_generados = 0

    for numero_destinos in sorted(fronteras, key=int):

        # Cargamos la instancia original.
        instancia = cargar_json(
            DIRECTORIO_DATASETS /
            f"instancia_{numero_destinos}.json"
        )

        # Reconstruimos el grafo para validar las rutas.
        grafo = construir_grafo(instancia)

        for algoritmo in ALGORITMOS:

            frontera = fronteras[
                numero_destinos
            ].get(algoritmo, [])

            if not frontera:

                print(
                    f"Sin soluciones: N={numero_destinos}, "
                    f"{algoritmo}"
                )

                continue

            # Seleccionamos una solución representativa.
            solucion = seleccionar_solucion(frontera)

            # Validamos nuevamente la ruta antes de
            # generar cualquier representación.
            comprobacion = validar_ruta(
                instancia,
                grafo,
                solucion["ruta"]
            )

            if not comprobacion["valida"]:

                raise ValueError(
                    f"Ruta inválida: N={numero_destinos}, "
                    f"{algoritmo}"
                )

            print(
                f"N={numero_destinos} | "
                f"{algoritmo} | Ruta validada"
            )

            # Dibujamos únicamente rutas válidas.
            figura = dibujar_mapa(
                instancia,
                solucion,
                algoritmo
            )

            guardar_mapa(
                figura,
                f"06_ruta_{numero_destinos}_{algoritmo}"
            )

            mapas_generados += 1

    print(f"\nMapas generados: {mapas_generados}")
    print("Visualización de rutas finalizada.")


if __name__ == "__main__":
    main()
