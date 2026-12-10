
"""
Pruebas unitarias de las funciones geométricas.

Comprueban que las operaciones matemáticas son correctas
y que ningún desplazamiento inválido se considera seguro.
"""

import unittest

from geometria import (
    distancia,
    orientacion,
    punto_en_segmento,
    segmentos_intersectan,
    punto_en_poligono,
    segmento_intersecta_poligono,
    distancia_punto_segmento,
    distancia_punto_poligono,
    distancia_segmentos,
    distancia_segmento_poligono,
    punto_seguro,
    segmento_seguro
)


class TestGeometria(unittest.TestCase):

    def setUp(self):
        """
        Define un polígono cuadrado que se utilizará
        como zona prohibida en las pruebas.
        """

        self.poligono = [
            (2, 2),
            (4, 2),
            (4, 4),
            (2, 4)
        ]

        self.zonas = [self.poligono]

    # ========================================================
    # PRUEBAS DE DISTANCIAS Y ORIENTACIÓN
    # ========================================================

    def test_01_distancia_euclidea(self):
        # Triángulo rectángulo de lados 3, 4 y 5.
        self.assertAlmostEqual(
            distancia((1, 2), (4, 6)), 5.0
        )

    def test_02_orientacion_antihoraria(self):
        self.assertEqual(
            orientacion((0, 0), (4, 0), (2, 2)), 1
        )

    def test_03_orientacion_horaria(self):
        self.assertEqual(
            orientacion((0, 0), (4, 0), (2, -2)), -1
        )

    def test_04_orientacion_colineal(self):
        self.assertEqual(
            orientacion((0, 0), (4, 4), (2, 2)), 0
        )

    def test_05_punto_en_segmento(self):
        # El punto está alineado y dentro de los extremos.
        self.assertTrue(
            punto_en_segmento((2, 2), (0, 0), (4, 4))
        )

    def test_06_punto_fuera_segmento(self):
        # Está alineado, pero fuera de los extremos.
        self.assertFalse(
            punto_en_segmento((5, 5), (0, 0), (4, 4))
        )

    # ========================================================
    # PRUEBAS DE INTERSECCIÓN DE SEGMENTOS
    # ========================================================

    def test_07_segmentos_cruzados(self):
        # Ejemplo del entrenamiento 2 del tema 7.
        self.assertTrue(
            segmentos_intersectan(
                (0, 0), (4, 4), (0, 4), (4, 0)
            )
        )

    def test_08_segmentos_paralelos(self):
        self.assertFalse(
            segmentos_intersectan(
                (0, 0), (4, 0), (0, 2), (4, 2)
            )
        )

    def test_09_segmentos_con_extremo_comun(self):
        # Tocar un extremo también es una intersección.
        self.assertTrue(
            segmentos_intersectan(
                (0, 0), (2, 2), (2, 2), (4, 0)
            )
        )

    def test_10_segmentos_solapados(self):
        self.assertTrue(
            segmentos_intersectan(
                (0, 0), (4, 0), (2, 0), (6, 0)
            )
        )

    def test_11_segmentos_colineales_separados(self):
        self.assertFalse(
            segmentos_intersectan(
                (0, 0), (2, 0), (3, 0), (5, 0)
            )
        )

    # ========================================================
    # PRUEBAS DE PUNTOS Y POLÍGONOS
    # ========================================================

    def test_12_punto_dentro_poligono(self):
        self.assertTrue(
            punto_en_poligono((3, 3), self.poligono)
        )

    def test_13_punto_fuera_poligono(self):
        self.assertFalse(
            punto_en_poligono((1, 1), self.poligono)
        )

    def test_14_punto_sobre_borde(self):
        self.assertTrue(
            punto_en_poligono((2, 3), self.poligono)
        )

    def test_15_punto_sobre_vertice(self):
        self.assertTrue(
            punto_en_poligono((2, 2), self.poligono)
        )

    def test_16_poligono_concavo(self):
        # Polígono con forma de L.
        poligono = [
            (0, 0), (4, 0), (4, 1),
            (1, 1), (1, 4), (0, 4)
        ]

        self.assertTrue(
            punto_en_poligono((0.5, 3), poligono)
        )

        self.assertFalse(
            punto_en_poligono((3, 3), poligono)
        )

    # ========================================================
    # PRUEBAS DE SEGMENTOS Y POLÍGONOS
    # ========================================================

    def test_17_segmento_atraviesa_poligono(self):
        self.assertTrue(
            segmento_intersecta_poligono(
                (1, 3), (5, 3), self.poligono
            )
        )

    def test_18_segmento_fuera_poligono(self):
        self.assertFalse(
            segmento_intersecta_poligono(
                (1, 1), (5, 1), self.poligono
            )
        )

    def test_19_segmento_toca_vertice(self):
        self.assertTrue(
            segmento_intersecta_poligono(
                (1, 3), (3, 1), self.poligono
            )
        )

    def test_20_segmento_sobre_borde(self):
        self.assertTrue(
            segmento_intersecta_poligono(
                (1, 2), (5, 2), self.poligono
            )
        )

    def test_21_segmento_dentro_poligono(self):
        self.assertTrue(
            segmento_intersecta_poligono(
                (2.5, 2.5), (3.5, 3.5), self.poligono
            )
        )

    # ========================================================
    # PRUEBAS DE DISTANCIAS MÍNIMAS
    # ========================================================

    def test_22_distancia_punto_segmento(self):
        self.assertAlmostEqual(
            distancia_punto_segmento(
                (2, 3), (0, 0), (4, 0)
            ),
            3.0
        )

    def test_23_proyeccion_fuera_segmento(self):
        # La distancia mínima corresponde al extremo B.
        self.assertAlmostEqual(
            distancia_punto_segmento(
                (5, 0), (0, 0), (4, 0)
            ),
            1.0
        )

    def test_24_segmento_longitud_cero(self):
        # Comprueba que no se produce una división por cero.
        self.assertAlmostEqual(
            distancia_punto_segmento(
                (3, 4), (0, 0), (0, 0)
            ),
            5.0
        )

    def test_25_distancia_punto_poligono(self):
        self.assertAlmostEqual(
            distancia_punto_poligono(
                (1, 3), self.poligono
            ),
            1.0
        )

    def test_26_distancia_punto_interior(self):
        self.assertAlmostEqual(
            distancia_punto_poligono(
                (3, 3), self.poligono
            ),
            0.0
        )

    def test_27_distancia_segmentos(self):
        self.assertAlmostEqual(
            distancia_segmentos(
                (0, 0), (4, 0), (0, 2), (4, 2)
            ),
            2.0
        )

    def test_28_distancia_segmento_poligono(self):
        self.assertAlmostEqual(
            distancia_segmento_poligono(
                (1, 1), (5, 1), self.poligono
            ),
            1.0
        )

    def test_29_distancia_segmento_interseccion(self):
        self.assertAlmostEqual(
            distancia_segmento_poligono(
                (1, 3), (5, 3), self.poligono
            ),
            0.0
        )

    # ========================================================
    # PRUEBAS DE SEGURIDAD
    # ========================================================

    def test_30_punto_seguro(self):
        self.assertTrue(
            punto_seguro((1, 1), self.zonas)
        )

    def test_31_punto_inseguro(self):
        self.assertFalse(
            punto_seguro((3, 3), self.zonas)
        )

    def test_32_punto_demasiado_cercano(self):
        # Está fuera, pero a menos de 100 metros.
        self.assertFalse(
            punto_seguro((1.95, 3), self.zonas)
        )

    def test_33_segmento_seguro(self):
        self.assertTrue(
            segmento_seguro((1, 1), (5, 1), self.zonas)
        )

    def test_34_segmento_inseguro(self):
        # Ambos extremos están fuera, pero el segmento
        # atraviesa una zona prohibida.
        self.assertFalse(
            segmento_seguro((1, 3), (5, 3), self.zonas)
        )

    def test_35_segmento_tangente(self):
        # Una ruta que toca un vértice tampoco es válida.
        self.assertFalse(
            segmento_seguro((1, 3), (3, 1), self.zonas)
        )

    def test_36_segmento_margen_seguridad(self):
        # No atraviesa el polígono, pero incumple
        # el margen adicional solicitado.
        self.assertFalse(
            segmento_seguro(
                (1, 1.95), (5, 1.95),
                self.zonas, margen=0.1
            )
        )


# Permite ejecutar las pruebas directamente si el módulo
# geometria.py está disponible en la ruta de importación.
if __name__ == "__main__":
    unittest.main()
