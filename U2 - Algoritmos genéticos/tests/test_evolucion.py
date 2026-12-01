"""Pruebas de fórmulas, selección, invariantes y ejecución reproducible."""
import csv
import json
import math
from pathlib import Path
import random
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")

from evolucion import (Configuracion, Evolucion, decodificar,
                       longitud_cromosoma, pesos_ruleta)
from exportar import exportar
from funciones import FUNCIONES, f1, f2, min1, min2


class PruebasLibro(unittest.TestCase):
    def test_formulas_y_referencias(self):
        self.assertAlmostEqual(f1(0.1), 1.0, places=12)
        self.assertAlmostEqual(f1(0.3), math.exp(-2 * math.log(2) * 0.25**2), places=12)
        self.assertAlmostEqual(f2(0), 0, places=12)
        self.assertAlmostEqual(f2(31.5005), 22.313678, places=5)
        self.assertAlmostEqual(min1(3.08531), 0.0883634, places=7)
        self.assertAlmostEqual(min2(203.814), -201.843218, places=5)
        self.assertEqual(min2(-203.814), min2(203.814))

    def test_decodificacion_y_resolucion(self):
        self.assertEqual(decodificar([0, 0, 0], -250, 250), -250)
        self.assertEqual(decodificar([1, 1, 1], -250, 250), 250)
        self.assertEqual(decodificar([1, 0, 0], 0, 7), 1)
        self.assertEqual(decodificar([0, 0, 1], 0, 7), 4)
        for f in FUNCIONES.values():
            n = longitud_cromosoma(f.inferior, f.superior, 0.0001)
            self.assertLessEqual((f.superior - f.inferior) / (2**n - 1), 0.0001)

    def test_ruleta_con_valores_negativos_y_degenerados(self):
        valores = [-200, -100, -5]
        pesos = pesos_ruleta(valores, False)
        self.assertTrue(all(p > 0 for p in pesos))
        self.assertGreater(pesos[0], pesos[1])
        self.assertGreater(pesos[1], pesos[2])
        self.assertEqual(pesos_ruleta([0, 0, 0], True), [1, 1, 1])
        for maximizar in (True, False):
            pesos = pesos_ruleta([-2, -2, -2], maximizar)
            self.assertTrue(all(p == pesos[0] for p in pesos))
            self.assertGreater(sum(pesos), 0)

    def test_cuatro_funciones_limites_elitismo_y_convergencia(self):
        errores_admitidos = {"f1": 0.001, "f2": 0.05, "min1": 0.001, "min2": 0.1}
        for clave, f in FUNCIONES.items():
            with self.subTest(funcion=clave):
                e = Evolucion(Configuracion(funcion=clave))
                e.ejecutar()
                self.assertEqual(len(e.historial), 101)
                for g in e.historial:
                    self.assertEqual(len(g.posiciones), 100)
                    self.assertTrue(all(f.inferior <= x <= f.superior for x in g.posiciones))
                    self.assertTrue(all(math.isfinite(y) for y in g.aptitudes))
                    self.assertAlmostEqual(f.evaluar(g.mejor_x), g.mejor)
                for anterior, siguiente in zip(e.historial, e.historial[1:]):
                    signo = 1 if f.maximizar else -1
                    self.assertGreaterEqual(signo * siguiente.mejor, signo * anterior.mejor)
                self.assertLess(abs(e.historial[-1].mejor_historico - f.evaluar(f.optimos[0])),
                                errores_admitidos[clave])

    def test_reproducibilidad_sin_contaminar_azar(self):
        estado = random.getstate()
        a = Evolucion(Configuracion(generaciones=8))
        b = Evolucion(Configuracion(generaciones=8))
        for _ in range(8):
            a.paso()
            b.paso()
        self.assertEqual(a.historial, b.historial)
        self.assertEqual(random.getstate(), estado)
        c = Evolucion(Configuracion(semilla=43, generaciones=8))
        self.assertNotEqual(a.historial[0], c.historial[0])

    def test_historial_inmutable_y_clones_independientes(self):
        e = Evolucion(Configuracion(poblacion=10, generaciones=3, mutacion=1, cruce=1))
        inicial = e.historial[0]
        e.ejecutar()
        self.assertIs(inicial, e.historial[0])
        self.assertEqual(len({id(ind) for ind in e.poblacion}), 10)
        self.assertEqual(len({id(ind.fitness) for ind in e.poblacion}), 10)
        self.assertEqual(len(e.historial), 4)
        e.paso()
        self.assertEqual(len(e.historial), 4)

    def test_sin_elite_y_probabilidades_extremas(self):
        for prob in (0, 1):
            e = Evolucion(Configuracion(poblacion=3, generaciones=3,
                                        elite=0, cruce=prob, mutacion=prob))
            e.ejecutar()
            self.assertEqual(e.n_elite, 0)
            self.assertEqual(len(e.poblacion), 3)

    def test_validacion(self):
        for valores in ({"poblacion": 1}, {"generaciones": 0}, {"elite": 1},
                        {"cruce": math.nan}, {"mutacion": 2}, {"tolerancia": 0},
                        {"funcion": "desconocida"},
                        {"poblacion": 2000, "generaciones": 5000}):
            with self.subTest(valores=valores), self.assertRaises(ValueError):
                Evolucion(Configuracion(**valores))

    def test_exportacion_incluye_generacion_cero_y_todos_los_individuos(self):
        e = Evolucion(Configuracion(generaciones=3, poblacion=10))
        e.ejecutar()
        with tempfile.TemporaryDirectory() as tmp:
            exportar(e, tmp, indice=1)
            ruta = Path(tmp)
            with (ruta / "individuos.csv").open(encoding="utf-8-sig", newline="") as archivo:
                filas = list(csv.DictReader(archivo))
            self.assertEqual(len(filas), 40)
            self.assertEqual(filas[0]["generacion"], "0")
            self.assertEqual(filas[-1]["generacion"], "3")
            info = json.loads((ruta / "resumen.json").read_text(encoding="utf-8"))
            self.assertEqual(info["proyecto"], 1)
            self.assertEqual(info["version"], "1.0")
            self.assertEqual(info["generacion_grafica"], 1)
            self.assertEqual(info["generaciones_completadas"], 3)
            self.assertGreater((ruta / "grafica.png").stat().st_size, 10_000)


if __name__ == "__main__":
    unittest.main()
