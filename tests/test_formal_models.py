"""Finite cross-check against an independent reachability closure."""
from itertools import product
import unittest
from philibertas.dependencies import Dependency, DependencyGraph


class FiniteModelTests(unittest.TestCase):
    def test_exhaustive_three_node_dependency_model(self):
        nodes = [f"claim-version:{i:064x}" for i in range(3)]
        possible = list(product(nodes, nodes))
        for mask in range(1 << len(possible)):
            pairs = [edge for j, edge in enumerate(possible) if mask & (1 << j)]
            defined = {node for pair in pairs for node in pair}
            graph = DependencyGraph(Dependency(a, b, "requires") for a, b in pairs)
            for root in sorted(defined):
                reachable = {root}
                while True:
                    expanded = reachable | {b for a, b in pairs if a in reachable}
                    if expanded == reachable:
                        break
                    reachable = expanded
                found = graph.recheck([root])
                self.assertEqual(set(found.reverify), reachable - {root}, (mask, root))
                self.assertLessEqual(found.edge_visits, len(pairs))
