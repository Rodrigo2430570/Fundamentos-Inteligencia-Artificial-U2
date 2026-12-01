import unittest
from itertools import product

from genetico import CROSSOVERS, MUTATIONS, SELECTIONS, Evolution, Settings, attacking_pairs, swap


class EvolutionTests(unittest.TestCase):
    def test_diversidad_y_herencia_con_todos_los_operadores(self):
        for selection, crossover, mutation in product(SELECTIONS, CROSSOVERS, MUTATIONS):
            with self.subTest(selection=selection, crossover=crossover, mutation=mutation):
                engine = Evolution(Settings(size=12, limit=8, seed=73, selection=selection,
                                            crossover=crossover, mutation=mutation))
                for _ in range(8):
                    engine.advance(collect=True)
                self.assertEqual(len(engine.history), 9)
                for index, record in enumerate(engine.history):
                    self.assertEqual(record.unique, len({individual.genes for individual in record.population}))
                    parents = {item.genes for item in engine.history[index-1].population} if index else set()
                    for individual in record.population:
                        genes = individual.genes
                        self.assertEqual(sorted(genes), list(range(12)))
                        self.assertEqual(individual.conflicts, len(attacking_pairs(genes)))
                        if individual.mutation:
                            genes = swap(genes, *individual.mutation)
                        self.assertLessEqual(set(individual.parents), parents)
                        if len(individual.parents) == 1:
                            self.assertEqual(genes, individual.parents[0])
                        if len(individual.parents) == 2 and crossover == "Ciclos (CX)":
                            for col, row in enumerate(genes):
                                self.assertIn(row, (individual.parents[0][col], individual.parents[1][col]))

    def test_galeria_reanuda_y_distingue_las_dos_soluciones(self):
        settings = Settings(size=4, population=18, seed=6)
        engine = Evolution(settings)
        while engine.can_advance:
            engine.advance()
        self.assertEqual(list(engine.solutions.values()), [1])
        engine.advance()
        self.assertEqual(len(engine.history), 2)
        while engine.can_collect:
            engine.advance(collect=True)
        self.assertEqual(list(engine.solutions.values()), [1, 2])
        self.assertEqual(set(engine.solutions), {(1, 3, 0, 2), (2, 0, 3, 1)})
        self.assertFalse(engine.can_collect)

    def test_limite_y_tamanos_especiales(self):
        engine = Evolution(Settings(size=24, limit=1, crossover_rate=0, mutation_rate=0))
        engine.advance(collect=True)
        self.assertFalse(engine.can_collect)
        for size in (1, 2, 3):
            with self.subTest(size=size):
                engine = Evolution(Settings(size=size))
                self.assertFalse(engine.can_advance)
                self.assertFalse(engine.can_collect)
                self.assertEqual(len(engine.solutions), int(size == 1))


if __name__ == "__main__":
    unittest.main()
