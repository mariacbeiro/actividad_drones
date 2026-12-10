
"""
Pruebas unitarias de las funciones de Pareto.

Comprueban la dominancia, la eliminación de
soluciones dominadas y la conservación de
soluciones con objetivos enfrentados.
"""

import unittest

from pareto import (
    obtener_objetivos,
    domina,
    cota_dominada,
    actualizar_frontera
)


def crear_solucion(distancia, riesgo, recargas):
    """
    Crea una solución ficticia para las pruebas.
    """

    return {
        "distancia_total": distancia,
        "riesgo_total": riesgo,
        "numero_recargas": recargas
    }


class TestPareto(unittest.TestCase):

    def test_obtener_objetivos(self):
        # Comprobamos el orden de los tres objetivos.
        solucion = crear_solucion(25, 10, 2)

        self.assertEqual(
            obtener_objetivos(solucion),
            (25, 10, 2)
        )

    def test_dominancia_total(self):
        # La primera solución es mejor en todo.
        self.assertTrue(
            domina((20, 10, 1), (30, 15, 2))
        )

    def test_dominancia_parcial(self):
        # Mejora un objetivo y mantiene los otros.
        self.assertTrue(
            domina((20, 10, 1), (25, 10, 1))
        )

    def test_objetivos_enfrentados(self):
        # Una solución tiene menor distancia
        # y la otra tiene menor riesgo.
        self.assertFalse(
            domina((20, 15, 1), (25, 10, 1))
        )

    def test_objetivos_iguales(self):
        # Dos vectores iguales no se dominan
        # estrictamente entre sí.
        self.assertFalse(
            domina((20, 10, 1), (20, 10, 1))
        )

    def test_tercer_objetivo(self):
        # El número de recargas también influye.
        self.assertTrue(
            domina((20, 10, 1), (20, 10, 2))
        )

    def test_insertar_primera_solucion(self):
        frontera = []

        resultado = actualizar_frontera(
            frontera,
            crear_solucion(20, 10, 1)
        )

        self.assertTrue(resultado)
        self.assertEqual(len(frontera), 1)

    def test_rechazar_solucion_dominada(self):
        frontera = [
            crear_solucion(20, 10, 1)
        ]

        resultado = actualizar_frontera(
            frontera,
            crear_solucion(30, 15, 2)
        )

        self.assertFalse(resultado)
        self.assertEqual(len(frontera), 1)

    def test_eliminar_solucion_dominada(self):
        frontera = [
            crear_solucion(30, 15, 2)
        ]

        actualizar_frontera(
            frontera,
            crear_solucion(20, 10, 1)
        )

        self.assertEqual(len(frontera), 1)

        self.assertEqual(
            obtener_objetivos(frontera[0]),
            (20, 10, 1)
        )

    def test_conservar_no_dominadas(self):
        frontera = [
            crear_solucion(20, 15, 1)
        ]

        actualizar_frontera(
            frontera,
            crear_solucion(25, 10, 1)
        )

        self.assertEqual(len(frontera), 2)

    def test_rechazar_duplicados(self):
        frontera = [
            crear_solucion(20, 10, 1)
        ]

        resultado = actualizar_frontera(
            frontera,
            crear_solucion(20, 10, 1)
        )

        self.assertFalse(resultado)
        self.assertEqual(len(frontera), 1)

    def test_cota_dominada(self):
        frontera = [
            crear_solucion(20, 10, 1)
        ]

        self.assertTrue(
            cota_dominada((25, 15, 2), frontera)
        )

    def test_cota_prometedora(self):
        frontera = [
            crear_solucion(20, 10, 1)
        ]

        self.assertFalse(
            cota_dominada((15, 12, 1), frontera)
        )

    def test_cota_igual(self):
        frontera = [
            crear_solucion(20, 10, 1)
        ]

        self.assertTrue(
            cota_dominada((20, 10, 1), frontera)
        )


if __name__ == "__main__":
    unittest.main()
