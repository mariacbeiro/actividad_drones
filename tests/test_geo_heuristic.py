
"""
Pruebas unitarias del algoritmo heurístico geométrico.

Comprueban la generación de rutas, las restricciones
geométricas y energéticas, la frontera de Pareto
y la selección de rutas parciales.
"""

import unittest

from grafo import construir_grafo
from validar_datasets import validar_ruta

from geo_heuristic.heuristica import (
    resolver,
    calcular_puntuacion,
    calcular_escalas,
    seleccionar_mejores,
    generar_desplazamientos
)

from geo_heuristic.heuristica import (
    calcular_conectividad,
    estado_completable,
    calcular_costes_minimos,
    estimar_coste_pendiente
)

from test_branch_bound import crear_instancia

from unittest.mock import patch

class TestHeuristicaGeometrica(unittest.TestCase):

    def test_puntuacion_distancia(self):
        """
        Comprueba que se utiliza correctamente
        el peso asignado a la distancia.
        """

        estado = {
            "distancia": 4.0,
            "riesgo": 3.0,
            "recargas": 1
        }

        puntuacion = calcular_puntuacion(
            estado,
            (1.0, 0.0, 0.0),
            (8.0, 6.0)
        )

        self.assertAlmostEqual(
            puntuacion,
            0.5
        )

    def test_puntuacion_riesgo(self):
        """
        Comprueba el cálculo del objetivo de riesgo.
        """

        estado = {
            "distancia": 4.0,
            "riesgo": 3.0,
            "recargas": 1
        }

        puntuacion = calcular_puntuacion(
            estado,
            (0.0, 1.0, 0.0),
            (8.0, 6.0)
        )

        self.assertAlmostEqual(
            puntuacion,
            0.5
        )

    def test_puntuacion_recargas(self):
        """
        Comprueba que las recargas intervienen
        correctamente en la puntuación.
        """

        estado = {
            "distancia": 4.0,
            "riesgo": 3.0,
            "recargas": 2
        }

        puntuacion = calcular_puntuacion(
            estado,
            (0.0, 0.0, 1.0),
            (8.0, 6.0)
        )

        self.assertEqual(
            puntuacion,
            2.0
        )

    def test_escalas_positivas(self):
        """
        Comprueba que no existen escalas nulas
        que puedan provocar divisiones entre cero.
        """

        instancia = crear_instancia()

        grafo = construir_grafo(instancia)

        escalas = calcular_escalas(grafo)

        self.assertGreater(escalas[0], 0)
        self.assertGreater(escalas[1], 0)

    def test_seleccion_del_haz(self):
        """
        Comprueba que se conserva únicamente
        la cantidad de alternativas indicada.
        """

        candidatos = []

        for distancia in [5.0, 2.0, 3.0]:

            candidatos.append({
                "distancia": distancia,
                "riesgo": 1.0,
                "recargas": 0,
                "bateria": 90.0,
                "ruta": ["HUB", "D1"]
            })

        mejores = seleccionar_mejores(
            candidatos,
            (1.0, 0.0, 0.0),
            (5.0, 1.0),
            ancho_haz=2
        )

        self.assertEqual(len(mejores), 2)

        self.assertEqual(
            mejores[0]["distancia"],
            2.0
        )

        self.assertEqual(
            mejores[1]["distancia"],
            3.0
        )

    def test_sin_obstaculos(self):
        """
        Comprueba que se obtienen soluciones
        en una instancia sencilla.
        """

        instancia = crear_instancia()

        resultado = resolver(instancia)

        self.assertEqual(
            resultado["estado"],
            "COMPLETADO"
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

    def test_con_obstaculos(self):
        """
        Comprueba que las rutas obtenidas respetan
        las zonas de vuelo prohibido.
        """

        instancia = crear_instancia(
            con_obstaculo=True
        )

        grafo = construir_grafo(instancia)

        resultado = resolver(instancia, grafo)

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

    def test_tramo_prohibido(self):
        """
        Comprueba que un tramo directo que atraviesa
        un obstáculo no se puede utilizar.
        """

        instancia = crear_instancia(
            con_obstaculo=True,
            con_recarga=False
        )

        grafo = construir_grafo(instancia)

        desplazamientos = generar_desplazamientos(
            grafo,
            "HUB",
            "D3",
            set(),
            100.0,
            100.0
        )

        self.assertEqual(
            desplazamientos,
            []
        )

    def test_recarga_obligatoria(self):
        """
        Comprueba que el algoritmo puede realizar
        recargas cuando la autonomía es insuficiente.
        """

        instancia = crear_instancia(
            capacidad=8.0
        )

        resultado = resolver(instancia)

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            self.assertGreaterEqual(
                solucion["numero_recargas"],
                1
            )

    def test_bateria_insuficiente(self):
        """
        Comprueba que no se generan rutas cuando
        la batería impide realizar desplazamientos.
        """

        instancia = crear_instancia(
            capacidad=1.0
        )

        resultado = resolver(instancia)

        self.assertEqual(
            resultado["estado"],
            "SIN_SOLUCION"
        )

        self.assertEqual(
            resultado["numero_soluciones"],
            0
        )

    def test_sin_estaciones(self):
        """
        Comprueba el funcionamiento sin estaciones
        de recarga disponibles.
        """

        instancia = crear_instancia(
            con_recarga=False
        )

        resultado = resolver(instancia)

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            self.assertEqual(
                solucion["numero_recargas"],
                0
            )

    def test_visitas_unicas(self):
        """
        Comprueba que cada destino se visita
        exactamente una vez.
        """

        instancia = crear_instancia()

        resultado = resolver(instancia)

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        for solucion in resultado["frontera"]:

            ruta = solucion["ruta"]

            self.assertEqual(ruta[0], "HUB")
            self.assertEqual(ruta[-1], "HUB")
            self.assertEqual(ruta.count("HUB"), 2)

            for destino in instancia["destinos"]:

                self.assertEqual(
                    ruta.count(destino["id"]),
                    1
                )

    def test_frontera_no_dominada(self):
        """
        Comprueba de forma independiente que ninguna
        solución de la frontera domina a otra.
        """

        instancia = crear_instancia()

        resultado = resolver(instancia)

        frontera = resultado["frontera"]

        self.assertGreater(len(frontera), 0)

        for i, solucion_a in enumerate(frontera):

            for j, solucion_b in enumerate(frontera):

                if i == j:
                    continue

                a = (
                    solucion_a["distancia_total"],
                    solucion_a["riesgo_total"],
                    solucion_a["numero_recargas"]
                )

                b = (
                    solucion_b["distancia_total"],
                    solucion_b["riesgo_total"],
                    solucion_b["numero_recargas"]
                )

                domina = (
                    all(x <= y for x, y in zip(a, b))
                    and any(x < y for x, y in zip(a, b))
                )

                self.assertFalse(domina)

    def test_determinismo(self):
        """
        Comprueba que dos ejecuciones con los mismos
        parámetros generan los mismos objetivos.
        """

        instancia = crear_instancia()

        resultado_a = resolver(instancia)
        resultado_b = resolver(instancia)

        self.assertEqual(
            resultado_a["frontera"],
            resultado_b["frontera"]
        )

    def test_ancho_invalido(self):
        """
        Comprueba que se rechaza un ancho del haz
        igual o inferior a cero.
        """

        instancia = crear_instancia()

        with self.assertRaises(ValueError):

            resolver(
                instancia,
                ancho_haz=0
            )

    
    def test_conectividad_directa(self):
        """
        Comprueba que se detectan las conexiones
        directas entre nodos.
        """

        grafo = {
            "HUB": {"D1": {}},
            "D1": {"HUB": {}}
        }

        conectividad = calcular_conectividad(
            grafo,
            set()
        )

        self.assertIn(
            "D1",
            conectividad["HUB"]
        )

    def test_conectividad_mediante_estacion(self):
        """
        Comprueba que podemos alcanzar un destino
        pasando por una estación de recarga.
        """

        grafo = {
            "HUB": {"R1": {}},
            "R1": {"D1": {}},
            "D1": {}
        }

        conectividad = calcular_conectividad(
            grafo,
            {"R1"}
        )

        self.assertIn(
            "D1",
            conectividad["HUB"]
        )

    def test_no_atravesar_destinos(self):
        """
        Comprueba que no se utilizan otros destinos
        como nodos intermedios de un desplazamiento.
        """

        grafo = {
            "HUB": {"D1": {}},
            "D1": {"D2": {}},
            "D2": {}
        }

        conectividad = calcular_conectividad(
            grafo,
            set()
        )

        self.assertNotIn(
            "D2",
            conectividad["HUB"]
        )

    def test_estado_sin_regreso(self):
        """
        Comprueba que se descarta un estado desde
        el que no es posible regresar al hub.
        """

        conectividad = {
            "HUB": {"D1"},
            "D1": {"D2"},
            "D2": set()
        }

        estado = {
            "actual": "D1",
            "pendientes": {"D2"}
        }

        self.assertFalse(
            estado_completable(
                estado,
                "HUB",
                conectividad
            )
        )

    def test_estimacion_coste_pendiente(self):
        """
        Comprueba que se calcula correctamente
        la estimación del coste pendiente.
        """

        grafo = {
            "HUB": {
                "D1": {
                    "distancia": 2.0,
                    "riesgo": 1.0
                }
            },
            "D1": {
                "HUB": {
                    "distancia": 2.0,
                    "riesgo": 1.0
                }
            }
        }

        minimos = calcular_costes_minimos(grafo)

        estado = {
            "actual": "HUB",
            "pendientes": {"D1"}
        }

        estimacion = estimar_coste_pendiente(
            estado,
            "HUB",
            minimos,
            (1.0, 0.0, 0.0),
            (2.0, 1.0)
        )

        # La distancia pendiente es de 4 km.
        # Al normalizarla entre 2 obtenemos 2.
        self.assertAlmostEqual(
            estimacion,
            2.0
        )
    
    def test_reutilizacion_cache_estimaciones(self):
        """
        Comprueba que dos rutas con el mismo nodo
        actual y los mismos destinos pendientes
        reutilizan la estimación almacenada.
        """

        estado_1 = {
            "actual": "D1",
            "pendientes": {"D2"},
            "distancia": 2.0,
            "riesgo": 1.0,
            "recargas": 0,
            "bateria": 98.0,
            "ruta": ["HUB", "D1"]
        }

        estado_2 = {
            "actual": "D1",
            "pendientes": {"D2"},
            "distancia": 3.0,
            "riesgo": 1.5,
            "recargas": 1,
            "bateria": 99.0,
            "ruta": ["HUB", "R1", "D1"]
        }

        cache = {}

        # Simulamos la estimación para comprobar
        # cuántas veces se invoca la función.
        with patch(
            "geo_heuristic.heuristica.estimar_coste_pendiente",
            return_value=2.0
        ) as estimador:

            seleccionados = seleccionar_mejores(
                [estado_1, estado_2],
                (1.0, 0.0, 0.0),
                (1.0, 1.0),
                2,
                "HUB",
                {},
                cache
            )

            # Ambos estados deben conservarse.
            self.assertEqual(
                len(seleccionados),
                2
            )

            # La estimación debe calcularse
            # una sola vez para ambos estados.
            self.assertEqual(
                estimador.call_count,
                1
            )

            # Solo debe existir una entrada
            # en la caché de estimaciones.
            self.assertEqual(
                len(cache),
                1
            )




if __name__ == "__main__":
    unittest.main()
