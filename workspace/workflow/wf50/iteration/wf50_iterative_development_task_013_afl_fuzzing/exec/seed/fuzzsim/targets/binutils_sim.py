"""A more complex simulated target mimicking binutils-like structure.

Properties:
- 50 basic blocks, 80 edges
- Multiple nested conditionals
- Several crash paths of varying difficulty
- Rich set of rare edges
"""

from fuzzsim.program_model import SimulatedProgram, BasicBlock, Edge
from typing import Tuple, Set, Dict
import numpy as np


def build_binutils_sim() -> SimulatedProgram:
    """Build a binutils-like simulated program with 50 blocks and 80 edges."""
    blocks = [BasicBlock(i) for i in range(50)]

    edges = []
    edge_id = 0

    # Layer 0: entry (block 0) branches to 4 handlers
    for dst in [1, 2, 3, 4]:
        edges.append(Edge(edge_id, 0, dst))
        edge_id += 1

    # Layer 1: each handler branches to 2-3 sub-handlers
    # Block 1 -> 5, 6, 7
    for dst in [5, 6, 7]:
        edges.append(Edge(edge_id, 1, dst))
        edge_id += 1
    # Block 2 -> 8, 9
    for dst in [8, 9]:
        edges.append(Edge(edge_id, 2, dst))
        edge_id += 1
    # Block 3 -> 10, 11, 12
    for dst in [10, 11, 12]:
        edges.append(Edge(edge_id, 3, dst))
        edge_id += 1
    # Block 4 -> 13, 14
    for dst in [13, 14]:
        edges.append(Edge(edge_id, 4, dst))
        edge_id += 1

    # Layer 2: deeper processing blocks
    # Block 5 -> 15, 16
    for dst in [15, 16]:
        edges.append(Edge(edge_id, 5, dst))
        edge_id += 1
    # Block 6 -> 17, 18
    for dst in [17, 18]:
        edges.append(Edge(edge_id, 6, dst))
        edge_id += 1
    # Block 7 -> 19, 20
    for dst in [19, 20]:
        is_rare = (dst == 20)
        edges.append(Edge(edge_id, 7, dst, is_rare=is_rare))
        edge_id += 1
    # Block 8 -> 21, 22
    for dst in [21, 22]:
        edges.append(Edge(edge_id, 8, dst))
        edge_id += 1
    # Block 9 -> 23, 24
    for dst in [23, 24]:
        is_rare = (dst == 24)
        edges.append(Edge(edge_id, 9, dst, is_rare=is_rare))
        edge_id += 1
    # Block 10 -> 25, 26
    for dst in [25, 26]:
        edges.append(Edge(edge_id, 10, dst))
        edge_id += 1
    # Block 11 -> 27, 28
    for dst in [27, 28]:
        edges.append(Edge(edge_id, 11, dst, is_rare=(dst == 28)))
        edge_id += 1
    # Block 12 -> 29, 30
    for dst in [29, 30]:
        edges.append(Edge(edge_id, 12, dst))
        edge_id += 1
    # Block 13 -> 31, 32
    for dst in [31, 32]:
        edges.append(Edge(edge_id, 13, dst))
        edge_id += 1
    # Block 14 -> 33, 34
    for dst in [33, 34]:
        edges.append(Edge(edge_id, 14, dst, is_rare=(dst == 34)))
        edge_id += 1

    # Layer 3: converge to processing blocks
    # Blocks 15-34 -> blocks 35-44
    for src in range(15, 25):
        dst = 35 + (src - 15) // 2
        edges.append(Edge(edge_id, src, dst))
        edge_id += 1
    for src in range(25, 35):
        dst = 40 + (src - 25) // 2
        edges.append(Edge(edge_id, src, dst))
        edge_id += 1

    # Layer 4: final blocks -> exit blocks
    # Blocks 35-44 -> blocks 45-49
    for src in range(35, 45):
        dst = 45 + (src - 35) // 2
        is_crash = (src in [38, 43])  # crash paths
        is_rare = (src in [37, 42])
        edges.append(Edge(edge_id, src, dst, is_crash=is_crash, is_rare=is_rare))
        edge_id += 1

    # Back edges for loops
    edges.append(Edge(edge_id, 35, 5, is_rare=True))
    edge_id += 1
    edges.append(Edge(edge_id, 40, 10))
    edge_id += 1
    edges.append(Edge(edge_id, 42, 12))
    edge_id += 1

    # Additional cross-edges
    edges.append(Edge(edge_id, 16, 21))
    edge_id += 1
    edges.append(Edge(edge_id, 22, 30))
    edge_id += 1
    edges.append(Edge(edge_id, 28, 33, is_rare=True))
    edge_id += 1

    # Pad to 80 edges with additional paths
    while edge_id < 80:
        src = 45 + (edge_id % 5)
        dst = 49
        edges.append(Edge(edge_id, src, dst))
        edge_id += 1

    target_blocks = [38, 43, 49]
    return SimulatedProgram(blocks, edges, entry_block=0,
                            target_blocks=target_blocks)


class BinutilsSimProgram:
    """Wrapper with binutils-sim specific execution logic."""

    def __init__(self):
        self.program = build_binutils_sim()
        self.total_edges = len(self.program.edges)

    def execute(self, input_data: bytes) -> Tuple[Set[int], bool, float]:
        """Execute binutils_sim with input-dependent path selection."""
        edges_hit = set()
        is_crash = False
        exec_time = 0.002

        if len(input_data) < 2:
            return edges_hit, False, exec_time

        # Use first bytes to navigate through layers
        b0 = input_data[0] if len(input_data) > 0 else 0
        b1 = input_data[1] if len(input_data) > 1 else 0
        b2 = input_data[2] if len(input_data) > 2 else 0
        b3 = input_data[3] if len(input_data) > 3 else 0
        b4 = input_data[4] if len(input_data) > 4 else 0

        # Layer 0: select handler
        handler = b0 % 4
        edges_hit.add(handler)  # edge 0-3

        # Layer 1: sub-handler selection
        if handler == 0:
            sub = b1 % 3
            edges_hit.add(4 + sub)  # edges 4-6
            current = 5 + sub
        elif handler == 1:
            sub = b1 % 2
            edges_hit.add(7 + sub)  # edges 7-8
            current = 8 + sub
        elif handler == 2:
            sub = b1 % 3
            edges_hit.add(9 + sub)  # edges 9-11
            current = 10 + sub
        else:
            sub = b1 % 2
            edges_hit.add(12 + sub)  # edges 12-13
            current = 13 + sub

        exec_time += 0.001

        # Layer 2: deeper processing
        layer2_base = 14
        block_offset = current - 5
        if block_offset >= 0 and block_offset < 10:
            edge_in_layer2 = layer2_base + block_offset * 2 + (b2 % 2)
            if edge_in_layer2 < len(self.program.edges):
                edges_hit.add(edge_in_layer2)

        exec_time += 0.001

        # Layer 3: convergence
        layer3_start = 34
        convergence_edge = layer3_start + min(b3 % 10, 9)
        if convergence_edge < len(self.program.edges):
            edges_hit.add(convergence_edge)

        # Layer 4: final
        layer4_start = 54
        final_edge = layer4_start + min(b4 % 10, 9)
        if final_edge < len(self.program.edges):
            edge = self.program.edges[final_edge]
            edges_hit.add(final_edge)
            if edge.is_crash:
                is_crash = True

        exec_time += 0.001 * len(edges_hit)
        return edges_hit, is_crash, exec_time

    def get_total_edges(self) -> int:
        return self.total_edges

    def get_crash_edges(self) -> Set[int]:
        return self.program.get_crash_edges()

    def get_rare_edges(self) -> Set[int]:
        return self.program.get_rare_edges()
