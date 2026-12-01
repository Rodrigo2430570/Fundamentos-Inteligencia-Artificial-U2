"""Implementaciones paso a paso sobre matrices, independientes de la interfaz."""
from dataclasses import dataclass
from math import hypot, inf, isfinite

from graph_data import MatrixGraph


def number(value):
    if value == inf:
        return '∞'
    if value == -inf:
        return '−∞'
    return str(int(value)) if float(value).is_integer() else f'{value:.2f}'


@dataclass(frozen=True)
class Step:
    message: str
    distances: tuple
    parents: tuple
    active: tuple = ()
    edges: tuple = ()
    settled: tuple = ()
    frontier: tuple = ()
    changed: bool = True
    phase: str = ''
    matrix: tuple | None = None
    cells: tuple = ()
    next_matrix: tuple | None = None


@dataclass
class Run:
    name: str
    steps: list[Step]
    path: tuple
    path_edges: tuple
    cost: float
    heuristic: tuple = ()
    negative_cycle: bool = False


def reconstruct(parents, source, target):
    path, seen, u = [], set(), target
    while u != -1 and u not in seen:
        path.append(u)
        if u == source:
            return tuple(reversed(path))
        seen.add(u)
        u = parents[u]
    return ()


def finish(name, graph, steps, distances, parents, source, target, heuristic=()):
    path = reconstruct(parents, source, target) if isfinite(distances[target]) else ()
    edges = tuple(graph.best_edge[u][v] for u, v in zip(path, path[1:]))
    msg = ('Ruta óptima: ' + ' → '.join(str(graph.labels[u]) for u in path)
           + f'. Costo total: {number(distances[target])}.') if path else (
        f'No existe una ruta de {graph.labels[source]} a {graph.labels[target]}.')
    last = steps[-1]
    steps.append(Step(msg, tuple(distances), tuple(parents), settled=last.settled,
                      phase='Resultado', matrix=last.matrix))
    return Run(name, steps, path, edges, distances[target], tuple(heuristic))


def geometric_heuristic(graph, target):
    """h(v)=α·distancia euclidiana(v, destino), admisible y consistente.

    α=min(w(u,v)/distancia(u,v)) garantiza h(u)≤w(u,v)+h(v).
    La geometría es la original, independiente del zoom y de mover nodos.
    """
    scale = inf
    for u in range(graph.n):
        for v in range(graph.n):
            weight = graph.adjacency[u][v]
            if u != v and isfinite(weight):
                length = hypot(graph.positions[u][0] - graph.positions[v][0],
                               graph.positions[u][1] - graph.positions[v][1])
                if length:
                    scale = min(scale, weight / length)
    scale = scale if isfinite(scale) else 0
    x, y = graph.positions[target]
    return tuple(scale * hypot(px - x, py - y) for px, py in graph.positions)


def greedy_search(graph, source, target, astar=False):
    if any(w < 0 for w in graph.weights):
        raise ValueError('Dijkstra y A* requieren pesos no negativos.')
    n = graph.n
    distances, parents, closed = [inf] * n, [-1] * n, [False] * n
    distances[source] = 0
    h = geometric_heuristic(graph, target) if astar else (0,) * n
    name = 'A* (A estrella)' if astar else 'Dijkstra'
    steps = []

    def record(message, active=(), edges=(), changed=True, phase='Exploración'):
        steps.append(Step(message, tuple(distances), tuple(parents), active, edges,
                          tuple(i for i in range(n) if closed[i]),
                          tuple(i for i in range(n) if not closed[i] and isfinite(distances[i])),
                          changed, phase))

    record(f'Inicio en {graph.labels[source]}: distancia 0; las demás son ∞.', phase='Inicio')
    for _ in range(n):
        candidates = [i for i in range(n) if not closed[i] and isfinite(distances[i])]
        if not candidates:
            break
        u = min(candidates, key=lambda i: (distances[i] + h[i], i))
        closed[u] = True
        priority = distances[u] + h[u]
        record(f'Se fija {graph.labels[u]}: ' + (
            f'f = g + h = {number(distances[u])} + {number(h[u])} = {number(priority)}.'
            if astar else f'menor distancia pendiente, d = {number(distances[u])}.'), (u,))
        if u == target:
            break
        for v in range(n):
            weight = graph.adjacency[u][v]
            if u == v or closed[v] or not isfinite(weight):
                continue
            old, candidate = distances[v], distances[u] + weight
            improved = candidate < old
            if improved:
                distances[v], parents[v] = candidate, u
            record(f'{graph.labels[u]} → {graph.labels[v]}: {number(distances[u])} + '
                   f'{number(weight)} = {number(candidate)}; ' + (
                       f'mejora d[{graph.labels[v]}] de {number(old)} a {number(candidate)}.'
                       if improved else f'no mejora {number(old)}.'),
                   (u, v), (graph.best_edge[u][v],), improved)
    return finish(name, graph, steps, distances, parents, source, target, h if astar else ())


def dijkstra(graph, source, target):
    return greedy_search(graph, source, target)


def a_star(graph, source, target):
    return greedy_search(graph, source, target, astar=True)


def bellman_ford(graph, source, target):
    if not graph.directed:
        raise ValueError('Esta demostración de Bellman-Ford utiliza el grafo dirigido.')
    distances, parents = [inf] * graph.n, [-1] * graph.n
    distances[source] = 0
    steps = [Step(f'Inicio en {graph.labels[source]}; hasta |V|−1 = {graph.n - 1} pasadas.',
                  tuple(distances), tuple(parents), phase='Inicio')]
    for iteration in range(1, graph.n):
        changes = 0
        for e in range(graph.m):
            u, v, weight = graph.edge(e)
            candidate, old = distances[u] + weight, distances[v]
            improved = candidate < old
            if improved:
                distances[v], parents[v] = candidate, u
                changes += 1
            message = (f'e{e+1}: {graph.labels[u]} → {graph.labels[v]}. '
                       f'{number(distances[u])} + ({number(weight)}) = {number(candidate)}; ')
            message += (f'destino: {number(old)} → {number(candidate)}.' if improved else
                        'origen aún inalcanzable.' if not isfinite(distances[u]) else 'sin mejora.')
            steps.append(Step(message, tuple(distances), tuple(parents), (u, v), (e,),
                              changed=improved, phase=f'Pasada {iteration} / {graph.n - 1}'))
        steps.append(Step(f'Pasada {iteration}: {changes} mejoras.' + (
            ' Sin cambios: se puede terminar anticipadamente.' if not changes else ''),
            tuple(distances), tuple(parents), phase=f'Fin de pasada {iteration}'))
        if not changes:
            break
    # Propagar desde los vértices todavía relajables: solo sus descendientes
    # tienen distancia −∞. Un ciclo desconectado del origen no afecta la consulta.
    affected = [False] * graph.n
    for e in range(graph.m):
        u, v, w = graph.edge(e)
        if isfinite(distances[u]) and distances[u] + w < distances[v]:
            affected[v] = True
    has_cycle = any(affected)
    for _ in range(graph.n):
        for u in range(graph.n):
            for v in range(graph.n):
                if affected[u] and u != v and isfinite(graph.adjacency[u][v]):
                    affected[v] = True
    for v in range(graph.n):
        if affected[v]:
            distances[v], parents[v] = -inf, -1
    steps.append(Step('Comprobación adicional: ' + (
        'hay un ciclo negativo alcanzable; −∞ identifica los destinos afectados.' if has_cycle
        else 'no hay ciclos negativos alcanzables desde el origen.'),
        tuple(distances), tuple(parents), phase='Comprobación de ciclos'))
    if distances[target] == -inf:
        steps.append(Step('El destino es alcanzable desde un ciclo negativo: no existe '
                          'un costo mínimo finito.', tuple(distances), tuple(parents), phase='Resultado'))
        return Run('Bellman-Ford', steps, (), (), -inf, negative_cycle=True)
    run = finish('Bellman-Ford', graph, steps, distances, parents, source, target)
    run.negative_cycle = has_cycle
    return run


def floyd_warshall(graph, source, target):
    """Warshall-Floyd: distancias y siguiente salto para TODOS los pares."""
    n = graph.n
    d = [row[:] for row in graph.adjacency]
    next_hop = [[j if isfinite(d[i][j]) else -1 for j in range(n)] for i in range(n)]
    steps = []

    def segment_edges(start, end):
        result = []
        for _ in range(n):
            if start == end or next_hop[start][end] == -1:
                break
            following = next_hop[start][end]
            result.append(graph.best_edge[start][following])
            start = following
        return result

    def record(message, active=(), edges=(), cells=(), phase='Programación dinámica'):
        # Mostrar predecesores de la fila del origen, reconstruidos con siguiente salto.
        parents = [-1] * n
        for v in range(n):
            u, previous = source, -1
            for _ in range(n):
                if u == v or next_hop[u][v] == -1:
                    break
                previous, u = u, next_hop[u][v]
            if u == v:
                parents[v] = previous
        steps.append(Step(message, tuple(d[source]), tuple(parents), active, edges,
                          phase=phase, matrix=tuple(tuple(row) for row in d), cells=cells,
                          next_matrix=tuple(tuple(row) for row in next_hop)))

    record('D inicia con la matriz de pesos. Se prueban todos los pares (i, j) '
           'para cada intermediario k.', phase='Inicio')
    for k in range(n):
        changes = 0
        record(f'Intermediario k = {graph.labels[k]}. Se evalúa D[i,k] + D[k,j].',
               (k,), phase=f'Intermediario {k + 1} / {n}')
        for i in range(n):
            for j in range(n):
                candidate = d[i][k] + d[k][j]
                if candidate < d[i][j]:
                    old, left, right = d[i][j], d[i][k], d[k][j]
                    d[i][j], next_hop[i][j] = candidate, next_hop[i][k]
                    changes += 1
                    record(f'{graph.labels[i]} → {graph.labels[j]} vía {graph.labels[k]}: '
                           f'{number(left)} + {number(right)} = {number(candidate)} '
                           f'< {number(old)}. Se actualiza D[i,j].', (i, k, j),
                           edges=tuple(dict.fromkeys(segment_edges(i, k) + segment_edges(k, j))),
                           cells=((i, j), (i, k), (k, j)), phase=f'Intermediario {k + 1} / {n}')
        record(f'Intermediario {graph.labels[k]} completado: {n*n} pares evaluados, '
               f'{changes} mejoras. Las comparaciones sin mejora se omiten en la animación.',
               (k,), phase=f'Fin de intermediario {k + 1} / {n}')
    path = []
    if next_hop[source][target] != -1:
        u = source
        path.append(u)
        for _ in range(n):
            if u == target:
                break
            u = next_hop[u][target]
            path.append(u)
    msg = ('Ruta óptima: ' + ' → '.join(str(graph.labels[u]) for u in path)
           + f'. Costo total: {number(d[source][target])}.') if path else 'No existe ruta al destino.'
    record(msg + ' La matriz D contiene los resultados de todos los pares.', phase='Resultado')
    return Run('Warshall-Floyd', steps, tuple(path),
               tuple(graph.best_edge[u][v] for u, v in zip(path, path[1:])), d[source][target])


ALGORITHMS = {'Dijkstra': dijkstra, 'Bellman-Ford': bellman_ford,
              'Warshall-Floyd': floyd_warshall, 'A* (A estrella)': a_star}
