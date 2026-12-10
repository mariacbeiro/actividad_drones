
"""
Pruebas unitarias de las métricas de calidad
de las fronteras de Pareto.
"""

import math
import unittest

from metricas import (
    calcular_limites,
    normalizar_objetivos,
    normalizar_frontera,
    calcular_area_dominada,
    calcular_hipervolumen,
    calcular_diversidad,
    evaluar_frontera
)


def crear_solucion(distancia, riesgo, recargas):
    """Crea una solución ficticia para las pruebas."""

    return {
        "distancia_total": distancia,
        "riesgo_total": riesgo,
        "numero_recargas": recargas
    }


class TestMetricas(unittest.TestCase):

    def test_limites_comunes(self):
        """Calcula los límites de varias fronteras."""

        fronteras = [
            [crear_solucion(10, 5, 0)],
            [crear_solucion(20, 3, 2)]
        ]

        minimos, maximos = calcular_limites(fronteras)

        self.assertEqual(minimos, (10, 3, 0))
        self.assertEqual(maximos, (20, 5, 2))

    def test_limites_sin_soluciones(self):
        """Rechaza fronteras completamente vacías."""

        with self.assertRaises(ValueError):
            calcular_limites([[], []])

    def test_normalizacion(self):
        """Normaliza correctamente los tres objetivos."""

        resultado = normalizar_objetivos(
            (15, 4, 1),
            (10, 3, 0),
            (20, 5, 2)
        )

        self.assertEqual(
            resultado,
            (0.5, 0.5, 0.5)
        )

    def test_normalizacion_rango_cero(self):
        """Evita divisiones entre cero."""

        resultado = normalizar_objetivos(
            (10, 5, 0),
            (10, 5, 0),
            (10, 5, 0)
        )

        self.assertEqual(
            resultado,
            (0.0, 0.0, 0.0)
        )

    def test_normalizar_frontera(self):
        """Normaliza todas las soluciones de una frontera."""

        frontera = [
            crear_solucion(10, 5, 0),
            crear_solucion(20, 3, 2)
        ]

        resultado = normalizar_frontera(
            frontera,
            (10, 3, 0),
            (20, 5, 2)
        )

        self.assertEqual(
            resultado,
            [(0.0, 1.0, 0.0), (1.0, 0.0, 1.0)]
        )

    def test_area_un_punto(self):
        """Calcula el área de un único rectángulo."""

        resultado = calcular_area_dominada(
            [(1, 1)],
            (3, 3)
        )

        self.assertAlmostEqual(resultado, 4.0)

    def test_area_solapada(self):
        """Evita contar dos veces el área común."""

        resultado = calcular_area_dominada(
            [(1, 2), (2, 1)],
            (3, 3)
        )

        self.assertAlmostEqual(resultado, 3.0)

    def test_hipervolumen_un_punto(self):
        """Calcula el volumen de un único cubo."""

        resultado = calcular_hipervolumen(
            [(1, 1, 1)],
            (3, 3, 3)
        )

        self.assertAlmostEqual(resultado, 8.0)

    def test_hipervolumen_solapado(self):
        """Evita duplicar el volumen compartido."""

        resultado = calcular_hipervolumen(
            [(1, 2, 1), (2, 1, 1)],
            (3, 3, 3)
        )

        self.assertAlmostEqual(resultado, 6.0)

    def test_hipervolumen_tres_dimensiones(self):
        """Comprueba solapamientos en los tres objetivos."""

        resultado = calcular_hipervolumen(
            [
                (0, 1, 1),
                (1, 0, 1),
                (1, 1, 0)
            ],
            (2, 2, 2)
        )

        self.assertAlmostEqual(resultado, 4.0)

    def test_hipervolumen_punto_dominado(self):
        """Una solución dominada no aumenta el volumen."""

        resultado = calcular_hipervolumen(
            [(1, 1, 1), (2, 2, 2)],
            (3, 3, 3)
        )

        self.assertAlmostEqual(resultado, 8.0)

    def test_hipervolumen_duplicados(self):
        """Los puntos duplicados no aumentan el volumen."""

        resultado = calcular_hipervolumen(
            [(1, 1, 1), (1, 1, 1)],
            (3, 3, 3)
        )

        self.assertAlmostEqual(resultado, 8.0)

    def test_hipervolumen_vacio(self):
        """Una frontera vacía tiene volumen cero."""

        self.assertEqual(
            calcular_hipervolumen([]),
            0.0
        )

    def test_diversidad_dos_puntos(self):
        """Calcula la distancia euclídea en 3D."""

        resultado = calcular_diversidad(
            [(0, 0, 0), (1, 1, 1)]
        )

        self.assertAlmostEqual(
            resultado,
            math.sqrt(3)
        )

    def test_diversidad_tres_puntos(self):
        """Calcula la media de todas las parejas."""

        resultado = calcular_diversidad(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
        )

        esperado = (
            1 + 1 + math.sqrt(2)
        ) / 3

        self.assertAlmostEqual(
            resultado,
            esperado
        )

    def test_diversidad_un_punto(self):
        """Una única solución tiene diversidad cero."""

        self.assertEqual(
            calcular_diversidad([(0, 0, 0)]),
            0.0
        )

    def test_diversidad_vacia(self):
        """Una frontera vacía tiene diversidad cero."""

        self.assertEqual(
            calcular_diversidad([]),
            0.0
        )

    def test_diversidad_duplicados(self):
        """Los duplicados no alteran la diversidad."""

        resultado = calcular_diversidad(
            [
                (0, 0, 0),
                (0, 0, 0),
                (1, 0, 0)
            ]
        )

        self.assertAlmostEqual(resultado, 1.0)

    def test_evaluacion_completa(self):
        """Comprueba todas las métricas conjuntamente."""

        frontera = [
            crear_solucion(10, 3, 0)
        ]

        resultado = evaluar_frontera(
            frontera,
            (10, 3, 0),
            (20, 5, 2)
        )

        self.assertEqual(
            resultado["numero_soluciones"],
            1
        )

        self.assertAlmostEqual(
            resultado["hipervolumen_normalizado"],
            1.0
        )

        self.assertEqual(
            resultado["diversidad"],
            0.0
        )


if __name__ == "__main__":
    unittest.main()
