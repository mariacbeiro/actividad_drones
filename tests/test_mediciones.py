
"""
Pruebas unitarias de las funciones de medición
y análisis estadístico.
"""

import unittest
import tracemalloc

from grafo import construir_grafo
from test_branch_bound import crear_instancia

from mediciones import (
    medir_tiempo,
    medir_memoria,
    ejecutar_replica,
    calcular_estadisticas
)


class TestMediciones(unittest.TestCase):

    def setUp(self):
        """Prepara una instancia pequeña de prueba."""

        self.instancia = crear_instancia()

        self.grafo = construir_grafo(
            self.instancia
        )

    def test_media(self):
        """Comprueba el cálculo de la media."""

        resultado = calcular_estadisticas(
            [1, 2, 3, 4, 5]
        )

        self.assertEqual(resultado["media"], 3)

    def test_minimo_maximo(self):
        """Comprueba los valores extremos."""

        resultado = calcular_estadisticas(
            [3, 8, 2, 6]
        )

        self.assertEqual(resultado["minimo"], 2)
        self.assertEqual(resultado["maximo"], 8)

    def test_desviacion_estandar(self):
        """Comprueba la desviación estándar."""

        resultado = calcular_estadisticas(
            [2, 4, 6]
        )

        self.assertAlmostEqual(
            resultado["desviacion_estandar"],
            2.0
        )

    def test_valores_iguales(self):
        """Los valores iguales no tienen dispersión."""

        resultado = calcular_estadisticas(
            [5, 5, 5, 5, 5]
        )

        self.assertEqual(
            resultado["desviacion_estandar"],
            0.0
        )

    def test_unico_valor(self):
        """Gestiona una única medición."""

        resultado = calcular_estadisticas([5])

        self.assertEqual(resultado["media"], 5)

        self.assertEqual(
            resultado["desviacion_estandar"],
            0.0
        )

    def test_lista_vacia(self):
        """Rechaza una lista sin mediciones."""

        with self.assertRaises(ValueError):

            calcular_estadisticas([])

    def test_medicion_tiempo(self):
        """Comprueba la medición temporal."""

        resultado = medir_tiempo(
            "geo_heuristic",
            self.instancia,
            self.grafo
        )

        self.assertGreater(
            resultado["tiempo_ejecucion"],
            0
        )

        self.assertTrue(
            resultado["validacion"][
                "validacion_correcta"
            ]
        )

    def test_medicion_memoria(self):
        """Comprueba la medición de memoria pico."""

        resultado = medir_memoria(
            "geo_heuristic",
            self.instancia,
            self.grafo
        )

        self.assertGreater(
            resultado["memoria_pico_bytes"],
            0
        )

        self.assertGreaterEqual(
            resultado["memoria_pico_bytes"],
            resultado["memoria_actual_bytes"]
        )

        # Verificamos que la conversión a MiB
        # se realiza correctamente.
        self.assertAlmostEqual(
            resultado["memoria_pico_mib"],
            resultado["memoria_pico_bytes"] / (1024 ** 2)
        )

    def test_detener_tracemalloc(self):
        """Comprueba que se detiene el seguimiento."""

        medir_memoria(
            "geo_heuristic",
            self.instancia,
            self.grafo
        )

        self.assertFalse(
            tracemalloc.is_tracing()
        )

    def test_replica_completa(self):
        """Comprueba una réplica experimental."""

        resultado = ejecutar_replica(
            "geo_heuristic",
            self.instancia,
            self.grafo,
            replica=1,
            semilla=42
        )

        self.assertEqual(resultado["replica"], 1)
        self.assertEqual(resultado["semilla"], 42)

        self.assertGreater(
            resultado["tiempo_ejecucion"],
            0
        )

        self.assertGreater(
            resultado["memoria_pico_bytes"],
            0
        )

        self.assertGreater(
            resultado["numero_soluciones"],
            0
        )

        self.assertTrue(
            resultado["validacion"][
                "validacion_correcta"
            ]
        )


if __name__ == "__main__":
    unittest.main()
