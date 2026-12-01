"""Pruebas contra NetworkX y casos donde suelen fallar las rutas mínimas."""
import math
import unittest

import networkx as nx

from algorithms import a_star, bellman_ford, dijkstra, floyd_warshall, geometric_heuristic
from graph_data import DIRECTED_EDGES, from_edges, load_graph, to_networkx


class MatrixTests(unittest.TestCase):
    def test_reference_graphs_and_parallel_edges(self):
        for directed in (False, True):
            g = load_graph(directed)
            self.assertEqual((g.n, g.m), (30, 63))
            self.assertEqual(len(g.adjacency), 30)
            self.assertTrue(all(len(row) == 63 for row in g.incidence))
            self.assertEqual(g.adjacency[g.index(12)][g.index(16)], 3)
            self.assertEqual(g.multiplicity()[g.index(12)][g.index(16)], 2)
            for e in range(g.m):
                column = [row[e] for row in g.incidence]
                self.assertEqual(sum(abs(v) for v in column), 2)
                self.assertEqual(sum(column), 0 if directed else 2)
                u, v, weight = g.edge(e)
                a, b, original_weight = DIRECTED_EDGES[e]
                self.assertEqual({g.labels[u], g.labels[v]}, {a, b})
                self.assertEqual(weight, original_weight if directed else abs(original_weight))
                if directed:
                    self.assertEqual((g.labels[u], g.labels[v]), (a, b))
            if not directed:
                self.assertEqual(g.adjacency, [list(row) for row in zip(*g.adjacency)])

    def test_negative_weights(self):
        g = load_graph(True)
        self.assertEqual({(g.labels[u], g.labels[v], w) for u, v, w in (g.edge(e) for e in range(g.m)) if w < 0},
                         {(11, 21, -2), (11, 24, -7), (6, 9, -7), (9, 10, -3),
                          (666, 13, -777), (5, 20, -2), (3, 69, -6), (23, 16, -11)})
        self.assertEqual(load_graph().adjacency[g.index(666)][g.index(13)], 777)
        self.assertFalse(nx.negative_edge_cycle(to_networkx(g)))

    def test_corrected_bellman_route(self):
        g = load_graph(True)
        result = bellman_ford(g, g.index(29), g.index(70))
        self.assertEqual(result.cost, -734)
        self.assertEqual([g.labels[i] for i in result.path], [29, 7, 14, 4, 18, 666, 13, 16, 17, 70])


class RouteTests(unittest.TestCase):
    def assert_route(self, graph, run, source, target, expected):
        self.assertEqual(run.cost, expected)
        if math.isfinite(expected):
            self.assertEqual(run.path[0], source)
            self.assertEqual(run.path[-1], target)
            self.assertEqual(len(set(run.path)), len(run.path))
            self.assertEqual(sum(graph.adjacency[u][v] for u, v in zip(run.path, run.path[1:])), expected)
            self.assertEqual(sum(graph.weights[e] for e in run.path_edges), expected)
        else:
            self.assertFalse(run.path)

    def test_dijkstra_and_astar_all_900_pairs(self):
        g = load_graph()
        oracle = dict(nx.all_pairs_dijkstra_path_length(to_networkx(g)))
        for source in range(g.n):
            for target in range(g.n):
                for algorithm in (dijkstra, a_star):
                    with self.subTest(algorithm=algorithm.__name__, source=source, target=target):
                        self.assert_route(g, algorithm(g, source, target), source, target, oracle[source][target])

    def test_bellman_ford_distances_from_all_30_sources(self):
        g = load_graph(True)
        for source in range(g.n):
            oracle = nx.single_source_bellman_ford_path_length(to_networkx(g), source)
            run = bellman_ford(g, source, g.index(70))
            self.assertFalse(run.negative_cycle)
            self.assertEqual(run.steps[-1].distances, tuple(oracle.get(i, math.inf) for i in range(g.n)))
            self.assert_route(g, run, source, g.index(70), oracle.get(g.index(70), math.inf))

    def test_floyd_matrix_all_900_pairs_and_sample_routes(self):
        g = load_graph()
        oracle = dict(nx.all_pairs_dijkstra_path_length(to_networkx(g)))
        for source, target in [(29, 70), (12, 16), (666, 13), (44, 24), (0, 0)]:
            source, target = g.index(source), g.index(target)
            run = floyd_warshall(g, source, target)
            self.assert_route(g, run, source, target, oracle[source][target])
            self.assertEqual(run.steps[-1].matrix, tuple(tuple(oracle[i][j] for j in range(g.n)) for i in range(g.n)))

    def test_heuristic_consistency_and_admissibility(self):
        g = load_graph()
        oracle = dict(nx.all_pairs_dijkstra_path_length(to_networkx(g)))
        for target in range(g.n):
            h = geometric_heuristic(g, target)
            self.assertEqual(h[target], 0)
            for u in range(g.n):
                self.assertLessEqual(h[u], oracle[u][target] + 1e-9)
                for v in range(g.n):
                    self.assertLessEqual(h[u], g.adjacency[u][v] + h[v] + 1e-9)

    def test_unreachable_zero_weights_and_same_node(self):
        for directed in (False, True):
            g = from_edges([10, 20, 30, 40], [(10, 20, 0), (20, 30, 2)], directed)
            for algorithm in ([bellman_ford] if directed else [dijkstra, a_star, floyd_warshall]):
                self.assert_route(g, algorithm(g, 0, 2), 0, 2, 2)
                self.assert_route(g, algorithm(g, 0, 3), 0, 3, math.inf)
                self.assert_route(g, algorithm(g, 0, 0), 0, 0, 0)

    def test_reachable_negative_cycle_affects_only_descendants(self):
        g = from_edges(range(5), [(0, 1, 1), (1, 2, -3), (2, 1, 1), (2, 3, 2), (0, 4, 10)], True)
        affected = bellman_ford(g, 0, 3)
        self.assertTrue(affected.negative_cycle)
        self.assertEqual(affected.cost, -math.inf)
        self.assertEqual(affected.steps[-1].distances, (0, -math.inf, -math.inf, -math.inf, 10))
        self.assertFalse(affected.path)
        unaffected = bellman_ford(g, 0, 4)
        self.assert_route(g, unaffected, 0, 4, 10)

    def test_unreachable_negative_cycle(self):
        g = from_edges(range(4), [(0, 1, 2), (2, 3, -2), (3, 2, 1)], True)
        run = bellman_ford(g, 0, 1)
        self.assertFalse(run.negative_cycle)
        self.assert_route(g, run, 0, 1, 2)

    def test_negative_edge_rejected_by_nonnegative_algorithms(self):
        for algorithm in (dijkstra, a_star):
            with self.assertRaises(ValueError):
                algorithm(load_graph(True), 0, 1)

    def test_previous_steps_are_not_modified(self):
        g = load_graph()
        run = dijkstra(g, g.index(29), g.index(70))
        self.assertEqual(sum(math.isfinite(d) for d in run.steps[0].distances), 1)
        self.assertEqual(sum(math.isfinite(d) for d in run.steps[-1].distances), g.n)


if __name__ == '__main__':
    unittest.main()
