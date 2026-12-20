import itertools
import unittest
from philibertas.dependencies import Dependency, DependencyGraph, MAX_NODES


def ck(n):
    return f"claim-version:{n:064x}"


class DependencyTests(unittest.TestCase):
    def test_experiment_b_cycle_and_independent_support(self):
        a, b, c = (ck(i) for i in range(3))
        independent = Dependency("evidence:second", b, "independent_support")
        edges = [Dependency("evidence:first", a, "requires"), Dependency(a, b, "requires"),
                 Dependency(b, a, "supports"), independent,
                 Dependency("evidence:third", c, "independent_support")]
        expected = DependencyGraph(edges).recheck(["evidence:first"])
        self.assertEqual(expected.reverify, (a, b))
        self.assertEqual(expected.independent_support, (independent,))
        self.assertEqual(expected.edge_visits, 3)
        self.assertNotIn(c, expected.reverify)
        for ordering in itertools.permutations(edges):
            self.assertEqual(DependencyGraph(ordering).recheck(["evidence:first"]), expected)
        lost_both = DependencyGraph(edges).recheck(["evidence:first", "evidence:second"])
        self.assertEqual(lost_both.independent_support, ())

    def test_refuse_incompatible_and_unbounded_graphs(self):
        d = Dependency("evidence:test", ck(1), "requires")
        with self.assertRaises(ValueError):
            DependencyGraph([d, d])
        with self.assertRaises(ValueError):
            DependencyGraph([Dependency(ck(0), "evidence:test", "requires")])
        with self.assertRaises(ValueError):
            DependencyGraph(Dependency("evidence:test", ck(i), "requires") for i in range(MAX_NODES))
        with self.assertRaises(ValueError):
            DependencyGraph([d]).recheck(["evidence:not-present"])
