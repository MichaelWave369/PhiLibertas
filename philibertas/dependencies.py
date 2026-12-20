"""Bounded scoped reverification over typed evidence and claim-version nodes."""
from collections import defaultdict, deque
from dataclasses import dataclass
import re

MAX_NODES = 2048
MAX_EDGES = 8192
KEY = re.compile(r"(?:evidence:[A-Za-z0-9][A-Za-z0-9._:-]{0,127}|claim-version:[0-9a-f]{64})")


@dataclass(frozen=True, order=True)
class Dependency:
    source: str
    dependent: str
    relation: str  # requires | supports | independent_support


@dataclass(frozen=True)
class Recheck:
    invalidated: tuple[str, ...]
    reverify: tuple[str, ...]
    independent_support: tuple[Dependency, ...]
    edge_visits: int


class DependencyGraph:
    def __init__(self, edges):
        outgoing = defaultdict(list)
        seen = set()
        nodes = set()
        for edge in edges:
            if (type(edge) is not Dependency or type(edge.source) is not str
                    or type(edge.dependent) is not str or not KEY.fullmatch(edge.source)
                    or not KEY.fullmatch(edge.dependent) or not edge.dependent.startswith("claim-version:")
                    or edge.relation not in ("requires", "supports", "independent_support")):
                raise ValueError("Invalid typed dependency")
            if edge in seen:
                raise ValueError("Duplicate edge")
            seen.add(edge)
            nodes.update((edge.source, edge.dependent))
            if len(seen) > MAX_EDGES or len(nodes) > MAX_NODES:
                raise ValueError("Dependency budget exceeded")
            outgoing[edge.source].append(edge)
        self._edges = tuple(sorted(seen))
        self._outgoing = {node: tuple(sorted(edges)) for node, edges in outgoing.items()}
        self._nodes = frozenset(nodes)

    def recheck(self, invalidated):
        roots = set()
        for root in invalidated:
            if type(root) is not str or root not in self._nodes:
                raise ValueError("Unknown invalidation root")
            if root in roots:
                raise ValueError("Duplicate invalidation root")
            roots.add(root)
        visited = set(roots)
        queue = deque(sorted(roots))
        count = 0
        while queue:
            for edge in self._outgoing.get(queue.popleft(), ()):
                count += 1
                if edge.dependent not in visited:
                    visited.add(edge.dependent)
                    queue.append(edge.dependent)
        reverify = visited - roots
        preserved = tuple(edge for edge in self._edges if edge.relation == "independent_support"
                          and edge.source not in visited and edge.dependent in reverify)
        return Recheck(tuple(sorted(roots)), tuple(sorted(reverify)), preserved, count)
