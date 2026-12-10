
import unittest

from copy import deepcopy

from grafo import construir_grafo
from validar_datasets import validar_ruta

from test_branch_bound import crear_instancia

from integracion import (
    ALGORITMOS,
    validar_solucion,
    validar_frontera,
    ejecutar_algoritmo,
    ejecutar_instancia
)


class TestIntegracion(unittest.TestCase):

    def setUp(self):
        """
        Prepara una instancia pequeña antes
        de ejecutar cada prueba.
        """

        self.instancia = crear_instancia()

        self.grafo = construir_grafo(
            self.instancia
        )

        # Ruta factible conocida para las pruebas.
        ruta = [
            "HUB", "D1", "D2",
            "D3", "HUB"
        ]

        self.solucion = validar_ruta(
            self.instancia,
            self.grafo,
            ruta
        )

        self.solucion["ruta"] = ruta

    # ========================================================
    # 1. VALIDACIÓN DE SOLUCIONES
    # ========================================================

    def test_solucion_correcta(self):
        """Acepta una solución factible."""

        self.assertTrue(
            validar_solucion(
                self.instancia,
                self.grafo,
                self.solucion
            )
        )

    def test_distancia_incorrecta(self):
        """Detecta una distancia manipulada."""

        solucion = deepcopy(self.solucion)

        solucion["distancia_total"] += 1

        with self.assertRaises(ValueError):

            validar_solucion(
                self.instancia,
                self.grafo,
                solucion
            )

    def test_riesgo_incorrecto(self):
        """Detecta un riesgo manipulado."""

        solucion = deepcopy(self.solucion)

        solucion["riesgo_total"] += 1

        with self.assertRaises(ValueError):

            validar_solucion(
                self.instancia,
                self.grafo,
                solucion
            )

    def test_recargas_incorrectas(self):
        """Detecta un número incorrecto de recargas."""

        solucion = deepcopy(self.solucion)

        solucion["numero_recargas"] += 1

        with self.assertRaises(ValueError):

            validar_solucion(
                self.instancia,
                self.grafo,
                solucion
            )

    def test_historial_bateria_incorrecto(self):
        """Detecta un historial de batería manipulado."""

        solucion = deepcopy(self.solucion)

        solucion["historial_bateria"][0] = -1

        with self.assertRaises(ValueError):

            validar_solucion(
                self.instancia,
                self.grafo,
                solucion
            )

    def test_ruta_incorrecta(self):
        """Detecta una ruta con destinos repetidos."""

        solucion = deepcopy(self.solucion)

        solucion["ruta"] = [
            "HUB", "D1", "D2",
            "D1", "D3", "HUB"
        ]

        with self.assertRaises(ValueError):

            validar_solucion(
                self.instancia,
                self.grafo,
                solucion
            )

    # ========================================================
    # 2. VALIDACIÓN DE FRONTERAS
    # ========================================================

    def test_frontera_correcta(self):
        """Acepta una frontera con una solución válida."""

        resultado = {
            "estado": "COMPLETADO",
            "numero_soluciones": 1,
            "frontera": [self.solucion]
        }

        validacion = validar_frontera(
            self.instancia,
            self.grafo,
            resultado
        )

        self.assertTrue(
            validacion["validacion_correcta"]
        )

        self.assertEqual(
            validacion["soluciones_validadas"],
            1
        )

    def test_numero_soluciones_incorrecto(self):
        """Detecta inconsistencias en el número de soluciones."""

        resultado = {
            "estado": "COMPLETADO",
            "numero_soluciones": 2,
            "frontera": [self.solucion]
        }

        with self.assertRaises(ValueError):

            validar_frontera(
                self.instancia,
                self.grafo,
                resultado
            )
    
    def test_frontera_dominada(self):
        """Detecta una solución dominada en la frontera."""

        from pareto import domina, obtener_objetivos

        # Creamos una instancia sin obstáculos
        # y con batería suficiente.
        instancia = crear_instancia(
            capacidad=100.0,
            con_obstaculo=False,
            con_recarga=True
        )

        # Colocamos la estación entre el HUB y D1.
        instancia["estaciones_recarga"][0]["coordenadas"] = [
            1.0, 0.0
        ]

        grafo = construir_grafo(instancia)

        # Ruta sin recargas.
        ruta_a = [
            "HUB", "D1", "D2", "D3", "HUB"
        ]

        # Misma trayectoria con una recarga innecesaria.
        ruta_b = [
            "HUB", "R1", "D1", "D2", "D3", "HUB"
        ]

        # Validamos ambas rutas y calculamos sus objetivos.
        solucion_a = validar_ruta(
            instancia,
            grafo,
            ruta_a
        )

        solucion_b = validar_ruta(
            instancia,
            grafo,
            ruta_b
        )

        solucion_a["ruta"] = ruta_a
        solucion_b["ruta"] = ruta_b

        # Extraemos los vectores numéricos de objetivos.
        objetivos_a = obtener_objetivos(solucion_a)
        objetivos_b = obtener_objetivos(solucion_b)

        # Comprobamos que la primera solución domina
        # a la segunda por tener una recarga menos.
        self.assertTrue(
            domina(objetivos_a, objetivos_b)
        )

        # Creamos deliberadamente una frontera incorrecta.
        resultado = {
            "estado": "COMPLETADO",
            "numero_soluciones": 2,
            "frontera": [
                solucion_a,
                solucion_b
            ]
        }

        # El validador debe detectar la solución dominada
        # y lanzar una excepción.
        with self.assertRaises(ValueError):

            validar_frontera(
                instancia,
                grafo,
                resultado
            )


    # ========================================================
    # 3. EJECUCIÓN INTEGRADA
    # ========================================================

    def test_algoritmo_desconocido(self):
        """Rechaza un algoritmo inexistente."""

        with self.assertRaises(ValueError):

            ejecutar_algoritmo(
                "desconocido",
                self.instancia,
                self.grafo
            )

    def test_ejecucion_individual(self):
        """Ejecuta únicamente el algoritmo seleccionado."""

        resultado = ejecutar_instancia(
            self.instancia,
            algoritmo="geo_heuristic"
        )

        self.assertEqual(
            set(resultado["resultados"]),
            {"geo_heuristic"}
        )

        datos = resultado["resultados"]["geo_heuristic"]

        self.assertGreater(
            datos["numero_soluciones"],
            0
        )

        self.assertTrue(
            datos["validacion"]["validacion_correcta"]
        )

    def test_ejecucion_tres_algoritmos(self):
        """Ejecuta y valida los tres algoritmos."""

        resultado = ejecutar_instancia(
            self.instancia,
            algoritmo="todos",
            tiempo_maximo=5,
            iteraciones=50
        )

        self.assertEqual(
            set(resultado["resultados"]),
            set(ALGORITMOS)
        )

        for datos in resultado["resultados"].values():

            self.assertGreater(
                datos["numero_soluciones"],
                0
            )

            self.assertTrue(
                datos["validacion"]["validacion_correcta"]
            )

            self.assertGreaterEqual(
                datos["tiempo_ejecucion"],
                0
            )


if __name__ == "__main__":

    unittest.main()
