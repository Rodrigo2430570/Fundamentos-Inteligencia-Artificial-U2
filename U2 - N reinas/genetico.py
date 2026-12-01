"""Algoritmo genético con cromosomas que conservan una reina por fila y columna."""

from dataclasses import dataclass
from itertools import accumulate, combinations
from random import Random

Genes = tuple[int, ...]
SELECTIONS = ("Torneo", "Por rango")
CROSSOVERS = ("Orden (OX)", "Ciclos (CX)")
MUTATIONS = ("Intercambio guiado", "Intercambio al azar")


def count_conflicts(genes: Genes) -> int:
    n = len(genes)
    descending = [0] * (2 * n - 1)
    ascending = [0] * (2 * n - 1)
    total = 0
    for column, row in enumerate(genes):
        down, up = row - column + n - 1, row + column
        total += descending[down] + ascending[up]
        descending[down] += 1
        ascending[up] += 1
    return total


def attacking_pairs(genes: Genes) -> tuple[tuple[int, int], ...]:
    return tuple(
        (a, b) for a, b in combinations(range(len(genes)), 2)
        if b - a == abs(genes[b] - genes[a])
    )


def order_crossover(first: Genes, second: Genes, rng: Random):
    n = len(first)
    start, end = sorted(rng.sample(range(n + 1), 2))
    segment = first[start:end]
    remaining = [row for row in (*second[end:], *second[:end]) if row not in segment]
    tail_length = n - end
    return (*remaining[tail_length:], *segment, *remaining[:tail_length]), (
        f"OX conserva las columnas {start + 1}–{end} del primer padre y completa "
        "en el orden circular del segundo."
    )


def cycle_crossover(first: Genes, second: Genes):
    first_positions = {row: column for column, row in enumerate(first)}
    child = list(second)
    visited = set()
    cycle_count = 0
    for start in range(len(first)):
        if start in visited:
            continue
        column = start
        while column not in visited:
            visited.add(column)
            if cycle_count % 2 == 0:
                child[column] = first[column]
            column = first_positions[second[column]]
        cycle_count += 1
    return tuple(child), f"CX alterna los padres en {cycle_count} ciclos de posiciones."


def swap(genes: Genes, a: int, b: int) -> Genes:
    changed = list(genes)
    changed[a], changed[b] = changed[b], changed[a]
    return tuple(changed)


@dataclass(frozen=True, slots=True)
class Settings:
    size: int = 8
    population: int = 60
    limit: int = 400
    seed: int = 42
    crossover_rate: int = 90
    mutation_rate: int = 40
    selection: str = SELECTIONS[0]
    crossover: str = CROSSOVERS[0]
    mutation: str = MUTATIONS[0]

    def __post_init__(self):
        if not 1 <= self.size <= 24:
            raise ValueError("Usa entre 1 y 24 reinas.")
        if not 12 <= self.population <= 160:
            raise ValueError("Usa una población de 12 a 160 individuos.")
        if not 1 <= self.limit <= 1500:
            raise ValueError("Usa un límite de 1 a 1,500 generaciones.")
        if not (0 <= self.crossover_rate <= 100 and 0 <= self.mutation_rate <= 100):
            raise ValueError("Las probabilidades van de 0 a 100 %.")
        if (self.selection not in SELECTIONS or self.crossover not in CROSSOVERS
                or self.mutation not in MUTATIONS):
            raise ValueError("Selecciona operadores genéticos válidos.")


@dataclass(frozen=True, slots=True)
class Individual:
    genes: Genes
    conflicts: int
    origin: str
    parents: tuple[Genes, ...] = ()
    crossover: str = ""
    mutation: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class Generation:
    population: tuple[Individual, ...]
    average: float
    unique: int

    @property
    def best(self) -> Individual:
        return self.population[0]


class Evolution:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.rng = Random(settings.seed)
        self.ranks = tuple(accumulate(range(settings.population, 0, -1)))
        self.history: list[Generation] = []
        self.solutions: dict[Genes, int] = {}
        self._record([self._random("Inicial") for _ in range(settings.population)])

    @property
    def current(self) -> Generation:
        return self.history[-1]

    @property
    def can_advance(self) -> bool:
        return self.current.best.conflicts > 0 and self.can_collect

    @property
    def can_collect(self) -> bool:
        size = self.settings.size
        return (size >= 4 and len(self.history) - 1 < self.settings.limit
                and (size != 4 or len(self.solutions) < 2))

    def _record(self, individuals):
        ranked = tuple(sorted(individuals, key=lambda individual: individual.conflicts))
        average = sum(individual.conflicts for individual in ranked) / len(ranked)
        index = len(self.history)
        for individual in ranked:
            if individual.conflicts:
                break
            self.solutions.setdefault(individual.genes, index)
        self.history.append(Generation(ranked, average, len({item.genes for item in ranked})))

    def _random(self, origin):
        genes = tuple(self.rng.sample(range(self.settings.size), self.settings.size))
        return Individual(genes, count_conflicts(genes), origin)

    def _select(self):
        if self.settings.selection == "Torneo":
            candidates = self.rng.sample(self.current.population, 3)
            return min(candidates, key=lambda individual: individual.conflicts)
        return self.rng.choices(self.current.population, cum_weights=self.ranks, k=1)[0]

    def _mutate(self, genes):
        pairs = attacking_pairs(genes) if self.settings.mutation == MUTATIONS[0] else ()
        if not pairs:
            return tuple(self.rng.sample(range(len(genes)), 2))
        column = self.rng.choice(self.rng.choice(pairs))
        others = [index for index in range(len(genes)) if index != column]
        sample = self.rng.sample(others, min(6, len(others)))
        partner = min(sample, key=lambda other: count_conflicts(swap(genes, column, other)))
        return column, partner

    def _offspring(self):
        settings = self.settings
        genes = self._select().genes
        parents = (genes,)
        description = ""
        if self.rng.randrange(100) < settings.crossover_rate:
            second = self._select().genes
            parents = (genes, second)
            if settings.crossover == CROSSOVERS[0]:
                genes, description = order_crossover(genes, second, self.rng)
            else:
                genes, description = cycle_crossover(genes, second)

        conflicts = count_conflicts(genes)
        mutation = None
        # Un hijo con cero conflictos ya cumple el objetivo.
        if self.rng.randrange(100) < settings.mutation_rate and conflicts:
            mutation = self._mutate(genes)
            genes = swap(genes, *mutation)
            conflicts = count_conflicts(genes)
        if description:
            origin = "Cruza + mutación" if mutation else "Cruza"
        else:
            origin = "Mutación" if mutation else "Copia"
        return Individual(genes, conflicts, origin, parents, description, mutation)

    def advance(self, *, collect=False):
        if not (self.can_collect if collect else self.can_advance):
            return self.current
        best = self.current.best
        incoming = max(1, self.settings.population // 12)
        next_population = [Individual(best.genes, best.conflicts, "Élite", (best.genes,))]
        next_population.extend(
            self._offspring() for _ in range(self.settings.population - incoming - 1)
        )
        next_population.extend(self._random("Nuevo aleatorio") for _ in range(incoming))
        self._record(next_population)
        return self.current
