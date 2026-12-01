"""Grafos de las imágenes: la representación de trabajo son matrices.

La lista de aristas se utiliza solamente para transcribir los datos iniciales.
No hay listas enlazadas ni objetos de nodos conectados mediante punteros.
"""
from dataclasses import dataclass
from math import inf


# Coordenadas de la primera imagen. También se usan para el grafo dirigido.
POSITIONS = {
    29: (41, 126), 7: (185, 126), 21: (41, 229), 11: (142, 292),
    24: (41, 338), 14: (236, 292), 10: (236, 387), 27: (236, 475),
    6: (339, 194), 9: (339, 292), 4: (339, 446), 18: (436, 446),
    666: (479, 522), 15: (487, 194), 8: (436, 292), 0: (655, 140),
    1: (618, 292), 12: (542, 433), 13: (597, 511), 44: (750, 97),
    3: (750, 205), 2: (750, 300), 23: (678, 369), 5: (881, 146),
    69: (875, 284), 17: (820, 392), 16: (725, 461), 20: (990, 194),
    25: (1001, 310), 70: (959, 405),
}

# Origen, destino y peso de la SEGUNDA imagen, en orden estable e1…eM.
# Las dos aristas 12 → 16 son paralelas y se conservan por separado.
DIRECTED_EDGES = (
    (29, 7, 5), (21, 29, 3), (24, 21, 2), (11, 21, -2),
    (7, 11, 5), (11, 24, -7), (11, 14, 9), (10, 11, 7),
    (7, 14, 3), (6, 7, 10), (6, 14, 5), (9, 14, 5),
    (10, 14, 9), (14, 4, 8), (6, 9, -7), (9, 10, -3),
    (10, 4, 6), (10, 27, 9), (27, 4, 3), (27, 666, 1),
    (4, 18, 5), (18, 666, 6), (18, 12, 4), (666, 12, 7),
    (666, 13, -777), (13, 12, 9), (13, 16, 3), (12, 16, 16),
    (12, 16, 3), (16, 17, 7), (17, 70, 6), (70, 69, 8),
    (25, 70, 17), (69, 25, 6), (20, 25, 7), (69, 20, 3),
    (5, 20, -2), (69, 5, 3), (3, 5, 2), (44, 5, 69),
    (44, 3, 80), (0, 44, 70), (2, 3, 9), (3, 69, -6),
    (2, 69, 11), (17, 69, 4), (17, 2, 5), (23, 2, 3),
    (1, 23, 7), (23, 16, -11), (1, 2, 3), (1, 0, 2),
    (0, 15, 8), (15, 6, 3), (15, 8, 2), (6, 8, 4),
    (1, 8, 7), (15, 1, 8), (1, 7, 20), (10, 1, 5),
    (4, 8, 15), (8, 12, 9), (1, 12, 7),
)


@dataclass
class MatrixGraph:
    labels: tuple[int, ...]
    directed: bool
    adjacency: list[list[float]]  # mínimo peso; infinito = sin conexión
    incidence: list[list[int]]   # filas: vértices; columnas: aristas
    weights: list[float]         # peso de cada columna de incidencia
    best_edge: list[list[int]]   # columna que realiza el peso mínimo
    positions: tuple[tuple[float, float], ...]

    @property
    def n(self):
        return len(self.labels)

    @property
    def m(self):
        return len(self.weights)

    def index(self, label):
        return self.labels.index(label)

    def edge(self, column):
        """Reconstruye los extremos desde la matriz de incidencia."""
        if self.directed:
            u = next(i for i in range(self.n) if self.incidence[i][column] == -1)
            v = next(i for i in range(self.n) if self.incidence[i][column] == 1)
        else:
            u, v = (i for i in range(self.n) if self.incidence[i][column] == 1)
        return u, v, self.weights[column]

    def multiplicity(self):
        """Adyacencia con número de aristas, sin perder las paralelas."""
        result = [[0] * self.n for _ in range(self.n)]
        for e in range(self.m):
            u, v, _ = self.edge(e)
            result[u][v] += 1
            if not self.directed:
                result[v][u] += 1
        return result


def from_edges(labels, edges, directed=False, positions=None):
    """Construye las matrices; admite aristas paralelas, sin lazos."""
    labels, edges = tuple(labels), tuple(edges)
    n, m = len(labels), len(edges)
    adjacency = [[inf] * n for _ in range(n)]
    incidence = [[0] * m for _ in range(n)]
    best = [[-1] * n for _ in range(n)]
    weights = []
    for i in range(n):
        adjacency[i][i] = 0
    for e, (source, target, weight) in enumerate(edges):
        u, v = labels.index(source), labels.index(target)
        if u == v:
            raise ValueError('Esta representación de incidencia no admite lazos.')
        incidence[u][e] = -1 if directed else 1
        incidence[v][e] = 1
        weights.append(weight)
        if weight < adjacency[u][v]:
            adjacency[u][v], best[u][v] = weight, e
        if not directed and weight < adjacency[v][u]:
            adjacency[v][u], best[v][u] = weight, e
    coordinates = positions or {label: (i, 0) for i, label in enumerate(labels)}
    return MatrixGraph(labels, directed, adjacency, incidence, weights, best,
                       tuple(coordinates[label] for label in labels))


def load_graph(directed=False):
    edges = DIRECTED_EDGES if directed else tuple(
        (u, v, abs(w)) for u, v, w in DIRECTED_EDGES)
    return from_edges(sorted(POSITIONS), edges, directed, POSITIONS)


def to_networkx(graph):
    """Conversión auxiliar para distribución visual y verificación independiente.

    Los algoritmos educativos NO utilizan este objeto: consultan las matrices.
    """
    import networkx as nx
    result = nx.MultiDiGraph() if graph.directed else nx.MultiGraph()
    result.add_nodes_from(range(graph.n))
    for e in range(graph.m):
        u, v, w = graph.edge(e)
        result.add_edge(u, v, key=e, weight=w)
    return result
