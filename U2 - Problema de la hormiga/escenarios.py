"""Escenarios incorporados y formato JSON para reutilizar mapas."""

import json
from pathlib import Path

from rutas import Board, example_board


def from_grid(rows: tuple[str, ...]) -> Board:
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("La cuadrícula debe ser rectangular.")
    cells = {mark: [] for mark in "IM*#"}
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            if mark != ".":
                cells[mark].append((x, y))
    start, = cells["I"]
    goal, = cells["M"]
    return Board(width, len(rows), start, goal, frozenset(cells["*"]), frozenset(cells["#"]))


PRESETS = {
    "Sendero del bosque": (
        "Cuatro alimentos y pasos estrechos entre los muros.", example_board(),
    ),
    "Ruta de iniciación": (
        "Un alimento y dos pasillos para observar cada expansión.",
        from_grid((
            "..........", ".I..#.....", "....#..*..", "....#.....",
            "..........", "....####..", "........M.", "..........",
        )),
    ),
    "Paso por la meta": (
        "La hormiga pasa por la meta antes de recoger el último alimento.",
        from_grid((
            "##########", "##########", "##########", "#I...M..*#",
            "##########", "##########",
        )),
    ),
    "Alimento aislado": (
        "El alimento está cercado. Usa el editor para abrir un paso.",
        from_grid((
            "..........", ".I........", "...###....", "...#*#....",
            "...###....", "..........", "........M.", "..........",
        )),
    ),
}


def save_board(path: Path, board: Board):
    data = {
        "version": 1, "columnas": board.width, "filas": board.height,
        "inicio": board.start, "meta": board.goal,
        "alimentos": sorted(board.food), "muros": sorted(board.walls),
    }
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_board(path: Path) -> Board:
    def cell(pair):
        if (not isinstance(pair, list) or len(pair) != 2
                or any(type(value) is not int for value in pair)):
            raise ValueError("Las coordenadas deben escribirse como dos números enteros.")
        return tuple(pair)

    def cells(values):
        if not isinstance(values, list):
            raise ValueError("Los alimentos y los muros deben ser listas de coordenadas.")
        positions = frozenset(cell(value) for value in values)
        if len(positions) != len(values):
            raise ValueError("Hay coordenadas repetidas.")
        return positions

    with path.open(encoding="utf-8-sig") as source:
        raw = source.read(100_001)
    if len(raw) > 100_000:
        raise ValueError("El archivo excede el tamaño de un mapa de 20 × 20.")
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, RecursionError) as error:
        raise ValueError("El archivo no contiene un mapa JSON válido.") from error
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Se requiere un mapa en formato JSON versión 1.")
    width, height = data.get("columnas"), data.get("filas")
    if any(type(size) is not int or not 6 <= size <= 20 for size in (width, height)):
        raise ValueError("El mapa debe medir entre 6 y 20 filas y columnas.")
    return Board(width, height, cell(data.get("inicio")), cell(data.get("meta")),
                 cells(data.get("alimentos")), cells(data.get("muros")))
