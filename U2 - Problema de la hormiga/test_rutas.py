import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from escenarios import PRESETS, load_board, save_board
from rutas import ALGORITHMS, Search, generate_board


class SearchTests(unittest.TestCase):
    def test_escenarios_con_los_tres_algoritmos(self):
        expected = (35, 14, 10, None)
        for (name, (_, board)), length in zip(PRESETS.items(), expected):
            for algorithm in ALGORITHMS:
                with self.subTest(scenario=name, algorithm=algorithm):
                    search = Search(board, algorithm)
                    maximum = 1
                    while not search.finished:
                        search.step()
                        maximum = max(maximum, len(search.pending))
                        self.assertEqual(search.frontier, Counter(cell for cell, _ in search.pending))
                    self.assertEqual(search.peak_pending, maximum)
                    if length is None:
                        self.assertFalse(search.path)
                    else:
                        self.assertEqual(len(search.path) - 1, length)
                        self.assertLessEqual(board.food, set(search.path))
                        self.assertEqual(search.path[-1], board.goal)

    def test_generacion_reproducible_con_ocho_alimentos(self):
        board = generate_board(6, 6, 8, 45, 24)
        self.assertEqual(board, generate_board(6, 6, 8, 45, 24))
        self.assertEqual(len(board.food), 8)
        search = Search(board, "A*")
        while not search.finished:
            search.step()
        self.assertTrue(search.path)


class JsonTests(unittest.TestCase):
    def test_guardar_y_abrir_todos_los_escenarios(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "escenario.json"
            for name, (_, board) in PRESETS.items():
                with self.subTest(scenario=name):
                    save_board(path, board)
                    self.assertEqual(load_board(path), board)

    def test_json_invalido_y_coordenadas_solapadas(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "escenario.json"
            save_board(path, PRESETS["Sendero del bosque"][1])
            data = json.loads(path.read_text(encoding="utf-8"))
            for changes in (
                {"version": True}, {"columnas": 100}, {"inicio": [1, False]},
                {"muros": [[0, 0], [0, 0]]}, {"alimentos": [data["meta"]]},
            ):
                with self.subTest(changes=changes):
                    path.write_text(json.dumps(data | changes), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_board(path)
            path.write_text("[", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_board(path)


if __name__ == "__main__":
    unittest.main()
