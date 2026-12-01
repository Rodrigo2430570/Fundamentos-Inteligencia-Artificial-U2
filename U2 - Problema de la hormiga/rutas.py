"""Escenarios y búsqueda incremental en una cuadrícula de costo unitario."""

from collections import Counter, deque
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count
from random import Random

Cell = tuple[int, int]
State = tuple[Cell, int]
ALGORITHMS = ("A*", "BFS", "Dijkstra")
MAX_FOOD = 8


@dataclass(frozen=True, slots=True)
class Board:
    width: int
    height: int
    start: Cell
    goal: Cell
    food: frozenset[Cell] = frozenset()
    walls: frozenset[Cell] = frozenset()

    def __post_init__(self):
        targets = self.food | {self.start, self.goal}
        if self.start == self.goal or len(targets) != len(self.food) + 2:
            raise ValueError("El inicio, la meta y la comida ocupan casillas distintas.")
        if len(self.food) > MAX_FOOD:
            raise ValueError(f"El mapa admite hasta {MAX_FOOD} alimentos.")
        if targets & self.walls:
            raise ValueError("Una casilla ocupada por un obstáculo no es transitable.")
        if any(not (0 <= x < self.width and 0 <= y < self.height)
               for x, y in targets | self.walls):
            raise ValueError("Todas las casillas deben quedar dentro del mapa.")

    def neighbors(self, cell: Cell):
        x, y = cell
        for candidate in ((x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)):
            nx, ny = candidate
            if 0 <= nx < self.width and 0 <= ny < self.height and candidate not in self.walls:
                yield candidate


def example_board() -> Board:
    return Board(
        13, 10, (1, 1), (11, 8),
        frozenset({(2, 7), (6, 1), (9, 6), (11, 3)}),
        frozenset({(4, y) for y in range(8) if y != 4}
                  | {(8, y) for y in range(2, 10) if y != 7}
                  | {(x, 5) for x in range(9, 12)}),
    )


def generate_board(width: int, height: int, foods: int, density: int, seed: int) -> Board:
    if not (6 <= width <= 20 and 6 <= height <= 20):
        raise ValueError("Usa entre 6 y 20 filas y columnas.")
    if not (0 <= foods <= MAX_FOOD and 0 <= density <= 45):
        raise ValueError(f"Usa entre 0 y {MAX_FOOD} alimentos y entre 0 y 45 % de muros.")
    rng = Random(seed)
    cells = [(x, y) for y in range(height) for x in range(width)]
    for _ in range(30):
        walls = frozenset(rng.sample(cells, len(cells) * density // 100))
        unvisited = set(cells) - walls
        provisional = Board(width, height, *sorted(unvisited)[:2], walls=walls)
        components = []
        for cell in cells:
            if cell in unvisited:
                component = distances_from(provisional, cell)
                unvisited.difference_update(component)
                components.append(component)
        largest = max(components, key=len)
        if len(largest) >= foods + 2:
            start, goal, *food = rng.sample(list(largest), foods + 2)
            return Board(width, height, start, goal, frozenset(food), walls)
    raise ValueError("Reduce el porcentaje de obstáculos para conectar todos los objetivos.")


def distances_from(board: Board, origin: Cell) -> dict[Cell, int]:
    distances = {origin: 0}
    pending = deque([origin])
    while pending:
        cell = pending.popleft()
        for neighbor in board.neighbors(cell):
            if neighbor not in distances:
                distances[neighbor] = distances[cell] + 1
                pending.append(neighbor)
    return distances


def maze_heuristic(board: Board, targets: tuple[Cell, ...]):
    distances = {cell: distances_from(board, cell) for cell in (*targets, board.goal)}
    from_goal = distances[board.goal]
    if any(cell not in from_goal for cell in (board.start, *targets)):
        return lambda cell, remaining: 0

    @lru_cache(maxsize=None)
    def tree_cost(remaining: int) -> int:
        # Prim sobre las distancias reales del laberinto entre los objetivos.
        cheapest = {
            cell: from_goal[cell]
            for index, cell in enumerate(targets) if remaining & (1 << index)
        }
        total = 0
        while cheapest:
            closest = min(cheapest, key=cheapest.__getitem__)
            total += cheapest.pop(closest)
            for cell, cost in cheapest.items():
                cheapest[cell] = min(cost, distances[closest][cell])
        return total

    def estimate(cell: Cell, remaining: int) -> int:
        if not remaining:
            return from_goal[cell]
        nearest = min(
            distances[target][cell]
            for index, target in enumerate(targets) if remaining & (1 << index)
        )
        return nearest + tree_cost(remaining)

    return estimate


class Search:
    """Conserva la frontera entre llamadas para ejecutar una expansión a la vez."""

    def __init__(self, board: Board, algorithm: str):
        if algorithm not in ALGORITHMS:
            raise ValueError("Algoritmo desconocido.")
        self.board = board
        self.algorithm = algorithm
        targets = tuple(sorted(board.food))
        self.bits = {cell: 1 << index for index, cell in enumerate(targets)}
        self.estimate = maze_heuristic(board, targets) if algorithm == "A*" else None
        initial = (board.start, (1 << len(targets)) - 1)
        self.cost = {initial: 0}
        self.parents: dict[State, State] = {}
        self.queue: deque[State] = deque()
        self.heap: list[tuple[int, int, int, State]] = []
        self.order = count()
        self.pending: dict[State, int] = {}
        self.frontier: Counter[Cell] = Counter()
        self.peak_pending = 0
        self._enqueue(initial, 0)
        self.visited: set[Cell] = set()
        self.active: Cell | None = None
        self.remaining = initial[1]
        self.expanded = 0
        self.finished = False
        self.path: tuple[Cell, ...] = ()

    def _enqueue(self, state: State, moves: int):
        if state not in self.pending:
            self.frontier[state[0]] += 1
        self.pending[state] = moves
        self.peak_pending = max(self.peak_pending, len(self.pending))
        if self.algorithm == "BFS":
            self.queue.append(state)
        else:
            priority = moves
            if self.estimate is not None:
                priority += self.estimate(*state)
            heappush(self.heap, (priority, next(self.order), moves, state))

    def _next_state(self) -> State:
        if self.algorithm == "BFS":
            return self.queue.popleft()
        while self.heap:
            _, _, moves, state = heappop(self.heap)
            if self.pending.get(state) == moves:
                return state
        raise RuntimeError("La frontera quedó fuera de sincronía.")

    def step(self):
        if self.finished:
            return
        if not self.pending:
            self.finished = True
            return

        state = self._next_state()
        moves = self.pending.pop(state)
        cell, remaining = state
        self.frontier[cell] -= 1
        if not self.frontier[cell]:
            del self.frontier[cell]
        self.active, self.remaining = state
        self.visited.add(cell)
        self.expanded += 1
        if cell == self.board.goal and not remaining:
            path = [cell]
            while state in self.parents:
                state = self.parents[state]
                path.append(state[0])
            self.path = tuple(reversed(path))
            self.finished = True
            return

        for neighbor in self.board.neighbors(cell):
            candidate = (neighbor, remaining & ~self.bits.get(neighbor, 0))
            previous = self.cost.get(candidate)
            if previous is None or moves + 1 < previous:
                self.cost[candidate] = moves + 1
                self.parents[candidate] = state
                self._enqueue(candidate, moves + 1)
        self.finished = not self.pending
