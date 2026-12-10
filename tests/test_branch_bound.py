
"""
Pruebas unitarias del algoritmo Branch and Bound.

Se compara su frontera de Pareto con una enumeración
exhaustiva de referencia en instancias pequeñas.

También se comprueban las restricciones geométricas,
energéticas y el comportamiento ante un timeout.
"""

import unittest

from grafo import construir_grafo
from validar_datasets import validar_ruta
from exact_bb.branch_bound import resolver


# ============================================================
# 1. CREACIÓN DE INSTANCIAS DE PRUEBA
# ============================================================

def crear_instancia(
    capacidad=100.0,
    con_obstaculo=False,
    con_recarga=True
):
    """
    Crea una instancia pequeña de tres destinos.

    Permite modificar la capacidad de batería,
    añadir un obstáculo y utilizar una estación
    de recarga.
    """

    instancia = {
        "numero_destinos": 3,

        "hub": {
            "id": "HUB",
            "coordenadas": [0.0, 0.0]
        },

        "destinos": [
            {
                "id": "D1",
                "coordenadas": [2.0, 0.0]
            },
            {
                "id": "D2",
                "coordenadas": [4.0, 0.0]
            },
            {
                "id": "D3",
                "coordenadas": [4.0, 2.0]
            }
        ],

        "estaciones_recarga": [],

        "zonas_no_fly": [],

        "bateria": {
            "capacidad": capacidad,
            "inicial": capacidad,
            "consumo_por_km": 1.0,
            "factor_viento": 1.0
        }
    }

    # Añadimos una estación cuando sea necesario.
    if con_recarga:

        instancia["estaciones_recarga"].append({
            "id": "R1",
            "coordenadas": [2.0, 2.0]
        })

    # Añadimos un obstáculo que bloquea algunos
    # desplazamientos directos.
    if con_obstaculo:

        instancia["zonas_no_fly"].append({
            "id": "Z1",
            "vertices": [
                [2.5, 0.5],
                [3.5, 0.5],
                [3.5, 1.5],
                [2.5, 1.5]
            ]
        })

    return instancia


# ============================================================
# 2. ENUMERACIÓN EXHAUSTIVA DE REFERENCIA
# ============================================================

def enumeracion_exhaustiva(instancia, grafo):
    """
    Enumera todas las rutas factibles de una instancia
    pequeña sin utilizar cotas ni podas de dominancia.

    Las estaciones pueden repetirse después de realizar
    una entrega, pero no dentro del mismo intervalo
    entre entregas.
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

    soluciones = []

    def explorar(
        actual,
        pendientes,
        bateria,
        ruta,
        estaciones_usadas
    ):
        """
        Explora todas las continuaciones factibles.
        """

        # Si hemos visitado todos los destinos,
        # comprobamos si podemos regresar al hub.
        if not pendientes:

            arista = grafo[actual].get(hub)

            if (
                arista is not None
                and arista["consumo"] <= bateria + 1e-9
            ):

                ruta_completa = ruta + [hub]

                solucion = validar_ruta(
                    instancia,
                    grafo,
                    ruta_completa
                )

                solucion["ruta"] = ruta_completa

                soluciones.append(solucion)

        # Exploramos destinos y estaciones sin aplicar
        # ninguna cota sobre distancia o riesgo.
        for siguiente in sorted(pendientes | estaciones):

            if siguiente == actual:
                continue

            if siguiente in estaciones_usadas:
                continue

            arista = grafo[actual].get(siguiente)

            # No permitimos conexiones prohibidas.
            if arista is None:
                continue

            # No permitimos agotar la batería.
            if arista["consumo"] > bateria + 1e-9:
                continue

            nueva_bateria = max(
                0.0,
                bateria - arista["consumo"]
            )

            nuevos_pendientes = pendientes.copy()

            nuevas_estaciones = estaciones_usadas.copy()

            if siguiente in estaciones:

                nueva_bateria = capacidad

                nuevas_estaciones.add(siguiente)

            else:

                nuevos_pendientes.remove(siguiente)

                nuevas_estaciones.clear()

            explorar(
                siguiente,
                nuevos_pendientes,
                nueva_bateria,
                ruta + [siguiente],
                nuevas_estaciones
            )

    # Comenzamos en el hub con todos los destinos
    # pendientes y la batería inicial.
    explorar(
        hub,
        destinos,
        bateria_inicial,
        [hub],
        set()
    )

    return soluciones


# ============================================================
# 3. FRONTERA DE PARETO DE REFERENCIA
# ============================================================

def objetivos(solucion):
    """
    Extrae los tres objetivos de una solución.
    """

    return (
        solucion["distancia_total"],
        solucion["riesgo_total"],
        solucion["numero_recargas"]
    )


def frontera_referencia(soluciones):
    """
    Calcula la frontera comparando todas las soluciones
    entre sí.

    No utiliza las funciones de pareto.py para evitar
    que un posible error compartido oculte un fallo.
    """

    vectores = {
        objetivos(solucion)
        for solucion in soluciones
    }

    frontera = set()

    for candidato in vectores:

        dominado = False

        for otro in vectores:

            if otro == candidato:
                continue

            # Comprobación independiente de dominancia.
            if (
                otro[0] <= candidato[0]
                and otro[1] <= candidato[1]
                and otro[2] <= candidato[2]
            ):

                dominado = True

                break

        if not dominado:

            frontera.add(candidato)

    return frontera


def normalizar_frontera(frontera):
    """
    Redondea los objetivos únicamente para comparar
    resultados en las pruebas.

    Evita diferencias insignificantes debidas a la
    representación de números decimales.
    """

    return {
        (
            round(distancia, 9),
            round(riesgo, 9),
            recargas
        )
        for distancia, riesgo, recargas in frontera
    }


# ============================================================
# 4. PRUEBAS UNITARIAS
# ============================================================

class TestBranchBound(unittest.TestCase):

    def comparar_con_exhaustivo(self, instancia):
        """
        Ejecuta ambos métodos y comprueba que sus
        fronteras de Pareto coinciden.
        """

        grafo = construir_grafo(instancia)

        soluciones_exhaustivas = enumeracion_exhaustiva(
            instancia,
            grafo
        )

        esperada = frontera_referencia(
            soluciones_exhaustivas
        )

        # Sin límite temporal, porque estas instancias
        # son suficientemente pequeñas.
        resultado = resolver(
            instancia,
            grafo,
            tiempo_maximo=None
        )

        obtenida = {
            objetivos(solucion)
            for solucion in resultado["frontera"]
        }

        self.assertEqual(
            resultado["estado"],
            "COMPLETADO"
        )

        self.assertEqual(
            normalizar_frontera(obtenida),
            normalizar_frontera(esperada)
        )

        return resultado

    def test_sin_obstaculos(self):
        # Comparamos ambos métodos en un mapa libre.
        instancia = crear_instancia()

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

    def test_con_obstaculos(self):
        # Comprobamos la exactitud cuando existen
        # conexiones geométricamente prohibidas.
        instancia = crear_instancia(
            con_obstaculo=True
        )

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        self.assertGreater(
            resultado["estadisticas"]["podas_geometricas"],
            0
        )

    def test_recarga_obligatoria(self):
        # La batería no permite completar el circuito
        # sin utilizar una estación de recarga.
        instancia = crear_instancia(
            capacidad=8.0
        )

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            self.assertGreaterEqual(
                solucion["numero_recargas"],
                1
            )

        self.assertGreater(
            resultado["estadisticas"]["podas_bateria"],
            0
        )

    def test_bateria_insuficiente(self):
        # No existe ninguna ruta factible con esta
        # capacidad de batería.
        instancia = crear_instancia(
            capacidad=1.0
        )

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        self.assertEqual(
            resultado["numero_soluciones"],
            0
        )

    def test_sin_estaciones(self):
        # El algoritmo debe funcionar también cuando
        # no existen estaciones de recarga.
        instancia = crear_instancia(
            con_recarga=False
        )

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            self.assertEqual(
                solucion["numero_recargas"],
                0
            )

    def test_ciclos_entre_estaciones(self):
        # Añadimos una segunda estación para generar
        # posibles ciclos de recarga innecesarios.
        instancia = crear_instancia()

        instancia["estaciones_recarga"].append({
            "id": "R2",
            "coordenadas": [1.0, 2.0]
        })

        resultado = self.comparar_con_exhaustivo(
            instancia
        )

        # Revisamos que ninguna ruta repita estaciones
        # entre dos entregas consecutivas.
        estaciones = {"R1", "R2"}

        for solucion in resultado["frontera"]:

            usadas = set()

            for nodo in solucion["ruta"]:

                if nodo in estaciones:

                    self.assertNotIn(nodo, usadas)

                    usadas.add(nodo)

                else:

                    usadas.clear()

    def test_timeout(self):
        # Forzamos la interrupción inmediata.
        instancia = crear_instancia()

        grafo = construir_grafo(instancia)

        resultado = resolver(
            instancia,
            grafo,
            tiempo_maximo=0.0
        )

        self.assertEqual(
            resultado["estado"],
            "TIMEOUT"
        )

        self.assertFalse(
            resultado["busqueda_completa"]
        )

    def test_validacion_de_soluciones(self):
        # Validamos nuevamente todas las rutas
        # pertenecientes a la frontera obtenida.
        instancia = crear_instancia(
            con_obstaculo=True
        )

        grafo = construir_grafo(instancia)

        resultado = resolver(
            instancia,
            grafo,
            tiempo_maximo=None
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            validacion = validar_ruta(
                instancia,
                grafo,
                solucion["ruta"]
            )

            self.assertTrue(
                validacion["valida"]
            )

            self.assertEqual(
                validacion["destinos_visitados"],
                3
            )


if __name__ == "__main__":
    unittest.main()
