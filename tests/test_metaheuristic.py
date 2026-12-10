
import unittest
import random
import math

from grafo import construir_grafo
from validar_datasets import validar_ruta

from test_branch_bound import crear_instancia

from geo_heuristic.heuristica import (
    resolver as resolver_geometrico
)

from metaheuristic.recocido_simulado import (
    calcular_coste,
    generar_vecino,
    evaluar_ruta,
    probabilidad_aceptacion,
    resolver
)


class TestMetaheuristica(unittest.TestCase):

    # ========================================================
    # 1. PRUEBAS DE LA FUNCIÓN OBJETIVO
    # ========================================================

    def test_coste_ponderado(self):
        """Comprueba el cálculo del coste ponderado."""

        solucion = {
            "distancia_total": 10.0,
            "riesgo_total": 4.0,
            "numero_recargas": 2
        }

        coste = calcular_coste(
            solucion,
            (0.5, 0.25, 0.25),
            (5.0, 2.0)
        )

        self.assertAlmostEqual(coste, 2.0)

    # ========================================================
    # 2. PRUEBAS DE LA PROBABILIDAD DE ACEPTACIÓN
    # ========================================================

    def test_aceptar_mejora(self):
        """Una solución mejor siempre se acepta."""

        self.assertEqual(
            probabilidad_aceptacion(-2.0, 1.0),
            1.0
        )

    def test_aceptar_coste_igual(self):
        """Una solución de igual coste se acepta."""

        self.assertEqual(
            probabilidad_aceptacion(0.0, 1.0),
            1.0
        )

    def test_aceptar_empeoramiento(self):
        """Comprueba la fórmula exponencial."""

        self.assertAlmostEqual(
            probabilidad_aceptacion(1.0, 1.0),
            math.exp(-1.0)
        )

    def test_enfriamiento(self):
        """
        Una temperatura menor debe reducir
        la probabilidad de aceptar empeoramientos.
        """

        alta = probabilidad_aceptacion(
            1.0,
            10.0
        )

        baja = probabilidad_aceptacion(
            1.0,
            0.1
        )

        self.assertGreater(alta, baja)

    # ========================================================
    # 3. PRUEBAS DE GENERACIÓN DE VECINOS
    # ========================================================

    def test_vecinos_conservan_destinos(self):
        """
        Comprueba que las modificaciones mantienen
        todos los destinos y los extremos de la ruta.
        """

        ruta = [
            "HUB", "D1", "D2",
            "R1", "D3", "HUB"
        ]

        destinos = {"D1", "D2", "D3"}

        estaciones = {"R1"}

        rng = random.Random(42)

        # Generamos múltiples vecinos para probar
        # diferentes modificaciones aleatorias.
        for _ in range(200):

            vecino = generar_vecino(
                ruta,
                destinos,
                estaciones,
                rng
            )

            self.assertEqual(vecino[0], "HUB")

            self.assertEqual(vecino[-1], "HUB")

            self.assertEqual(vecino.count("HUB"), 2)

            for destino in destinos:

                self.assertEqual(
                    vecino.count(destino),
                    1
                )

    def test_vecino_no_modifica_original(self):
        """La ruta original debe permanecer intacta."""

        ruta = ["HUB", "D1", "D2", "HUB"]

        copia = ruta.copy()

        generar_vecino(
            ruta,
            {"D1", "D2"},
            {"R1"},
            random.Random(42)
        )

        self.assertEqual(ruta, copia)

    # ========================================================
    # 4. PRUEBAS DE RESTRICCIONES
    # ========================================================

    def test_rechazar_tramo_prohibido(self):
        """Rechaza una ruta que atraviesa un obstáculo."""

        instancia = crear_instancia(
            con_obstaculo=True
        )

        grafo = construir_grafo(instancia)

        ruta = [
            "HUB", "D3", "D2",
            "D1", "HUB"
        ]

        self.assertIsNone(
            evaluar_ruta(instancia, grafo, ruta)
        )

    def test_rechazar_bateria_insuficiente(self):
        """Rechaza una ruta sin batería suficiente."""

        instancia = crear_instancia(
            capacidad=1.0
        )

        grafo = construir_grafo(instancia)

        ruta = [
            "HUB", "D1", "D2",
            "D3", "HUB"
        ]

        self.assertIsNone(
            evaluar_ruta(instancia, grafo, ruta)
        )

    def test_rechazar_destino_repetido(self):
        """Rechaza visitas duplicadas a destinos."""

        instancia = crear_instancia()

        grafo = construir_grafo(instancia)

        ruta = [
            "HUB", "D1", "D2",
            "D1", "D3", "HUB"
        ]

        self.assertIsNone(
            evaluar_ruta(instancia, grafo, ruta)
        )

    # ========================================================
    # 5. PRUEBAS DEL ALGORITMO COMPLETO
    # ========================================================

    def test_soluciones_factibles(self):
        """Todas las soluciones finales deben ser válidas."""

        instancia = crear_instancia(
            con_obstaculo=True
        )

        grafo = construir_grafo(instancia)

        resultado = resolver(
            instancia,
            grafo,
            semilla=42,
            iteraciones_maximas=50
        )

        self.assertEqual(
            resultado["estado"],
            "COMPLETADO"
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

            self.assertTrue(validacion["valida"])

    def test_recarga_obligatoria(self):
        """Comprueba una instancia que exige recargas."""

        instancia = crear_instancia(
            capacidad=8.0
        )

        resultado = resolver(
            instancia,
            semilla=42,
            iteraciones_maximas=50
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

    def test_instancia_imposible(self):
        """No devuelve soluciones en una instancia imposible."""

        instancia = crear_instancia(
            capacidad=1.0
        )

        resultado = resolver(
            instancia,
            iteraciones_maximas=50
        )

        self.assertEqual(
            resultado["estado"],
            "SIN_SOLUCION"
        )

        self.assertEqual(
            resultado["numero_soluciones"],
            0
        )

    def test_reproducibilidad(self):
        """La misma semilla reproduce los resultados."""

        instancia = crear_instancia()

        resultado_1 = resolver(
            instancia,
            semilla=42,
            iteraciones_maximas=50
        )

        resultado_2 = resolver(
            instancia,
            semilla=42,
            iteraciones_maximas=50
        )

        # No comparamos los tiempos de ejecución.
        self.assertEqual(
            resultado_1["frontera"],
            resultado_2["frontera"]
        )

        self.assertEqual(
            resultado_1["estadisticas"],
            resultado_2["estadisticas"]
        )

    def test_frontera_no_dominada(self):
        """Comprueba la dominancia entre soluciones."""

        instancia = crear_instancia()

        resultado = resolver(
            instancia,
            iteraciones_maximas=50
        )

        frontera = resultado["frontera"]

        self.assertGreater(len(frontera), 0)

        for i, solucion_a in enumerate(frontera):

            for j, solucion_b in enumerate(frontera):

                if i == j:

                    continue

                objetivos_a = (
                    solucion_a["distancia_total"],
                    solucion_a["riesgo_total"],
                    solucion_a["numero_recargas"]
                )

                objetivos_b = (
                    solucion_b["distancia_total"],
                    solucion_b["riesgo_total"],
                    solucion_b["numero_recargas"]
                )

                domina = (
                    all(
                        a <= b
                        for a, b in zip(
                            objetivos_a,
                            objetivos_b
                        )
                    )
                    and any(
                        a < b
                        for a, b in zip(
                            objetivos_a,
                            objetivos_b
                        )
                    )
                )

                self.assertFalse(domina)

    def test_conservar_calidad_inicial(self):
        """
        Comprueba que cada solución inicial se
        conserva o es mejorada por la frontera final.
        """

        instancia = crear_instancia()

        inicial = resolver_geometrico(instancia)

        final = resolver(
            instancia,
            iteraciones_maximas=50
        )

        self.assertGreater(
            len(inicial["frontera"]),
            0
        )

        for solucion in inicial["frontera"]:

            encontrada = any(

                candidata["distancia_total"]
                <= solucion["distancia_total"]

                and candidata["riesgo_total"]
                <= solucion["riesgo_total"]

                and candidata["numero_recargas"]
                <= solucion["numero_recargas"]

                for candidata in final["frontera"]
            )

            self.assertTrue(encontrada)

    def test_iteraciones_invalidas(self):
        """Comprueba el rechazo de parámetros inválidos."""

        instancia = crear_instancia()

        with self.assertRaises(ValueError):

            resolver(
                instancia,
                iteraciones_maximas=0
            )


if __name__ == "__main__":

    unittest.main()
