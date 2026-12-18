"""Simulated target program with known CFG for deterministic fuzzing experiments."""

import numpy as np
from typing import List, Set, Tuple, Dict, Optional


class BasicBlock:
    """A basic block in the control flow graph."""

    def __init__(self, block_id: int, name: str = ""):
        self.block_id = block_id
        self.name = name or f"bb_{block_id}"


class Edge:
    """An edge in the control flow graph."""

    def __init__(self, edge_id: int, src: int, dst: int,
                 is_crash: bool = False, is_rare: bool = False):
        self.edge_id = edge_id
        self.src = src
        self.dst = dst
        self.is_crash = is_crash
        self.is_rare = is_rare


class SimulatedProgram:
    """A simulated target program with a known CFG.

    The program takes an input (bytes) and traces execution through the CFG
    based on input byte values. Returns which edges were hit.
    """

    def __init__(self, blocks: List[BasicBlock], edges: List[Edge],
                 entry_block: int = 0, target_blocks: Optional[List[int]] = None):
        self.blocks = {b.block_id: b for b in blocks}
        self.edges = edges
        self.edge_map: Dict[Tuple[int, int], Edge] = {}
        self.adj: Dict[int, List[Edge]] = {b.block_id: [] for b in blocks}
        self.entry_block = entry_block
        self.target_blocks = target_blocks or []

        for e in edges:
            self.edge_map[(e.src, e.dst)] = e
            self.adj[e.src].append(e)

    def execute(self, input_data: bytes) -> Tuple[Set[int], bool, float]:
        """Execute the program on the given input.

        Returns:
            (edges_hit, is_crash, exec_time)
            - edges_hit: set of edge IDs that were traversed
            - is_crash: whether a crash-triggering edge was hit
            - exec_time: simulated execution time (proportional to path length)
        """
        edges_hit = set()
        is_crash = False
        current_block = self.entry_block
        exec_time = 0.0
        input_pos = 0

        max_steps = 100  # prevent infinite loops

        for step in range(max_steps):
            outgoing = self.adj.get(current_block, [])
            if not outgoing:
                break

            # Determine which edge to take based on input byte
            if input_pos < len(input_data):
                byte_val = input_data[input_pos]
                input_pos += 1
            else:
                byte_val = 0

            # Select edge based on byte value modulo number of outgoing edges
            edge_idx = byte_val % len(outgoing)
            chosen_edge = outgoing[edge_idx]

            edges_hit.add(chosen_edge.edge_id)
            exec_time += 0.001  # 1ms per edge traversal

            if chosen_edge.is_crash:
                is_crash = True

            current_block = chosen_edge.dst

        return edges_hit, is_crash, exec_time

    def get_all_edge_ids(self) -> Set[int]:
        """Return all edge IDs in the program."""
        return {e.edge_id for e in self.edges}

    def get_crash_edges(self) -> Set[int]:
        """Return edge IDs that trigger crashes."""
        return {e.edge_id for e in self.edges if e.is_crash}

    def get_rare_edges(self) -> Set[int]:
        """Return edge IDs that are hard to reach."""
        return {e.edge_id for e in self.edges if e.is_rare}

    def get_shortest_distances(self, target_block_ids: List[int]) -> Dict[int, float]:
        """Compute shortest distance from each block to the nearest target block.

        Uses BFS/Dijkstra (all edges weight 1).
        Returns dict mapping block_id -> distance (inf if unreachable).
        """
        from collections import deque

        # Build reverse adjacency
        rev_adj: Dict[int, List[int]] = {bid: [] for bid in self.blocks}
        for e in self.edges:
            rev_adj[e.dst].append(e.src)

        distances: Dict[int, float] = {bid: float('inf') for bid in self.blocks}

        # BFS from each target block backwards
        queue = deque()
        for tb in target_block_ids:
            if tb in self.blocks:
                distances[tb] = 0.0
                queue.append(tb)

        while queue:
            node = queue.popleft()
            for pred in rev_adj.get(node, []):
                new_dist = distances[node] + 1.0
                if new_dist < distances[pred]:
                    distances[pred] = new_dist
                    queue.append(pred)

        return distances
