"""Simulated target program 'crashme' with known CFG.

Properties:
- 20 basic blocks, 30 edges
- Multiple execution paths of varying depth
- 2 crash paths (require specific multi-byte sequences)
- Some rare edges (require specific byte values)
- Known shortest distances from each block to target blocks
"""

from fuzzsim.program_model import SimulatedProgram, BasicBlock, Edge
from typing import Tuple, Set, Dict
import numpy as np


def build_crashme() -> SimulatedProgram:
    """Build the 'crashme' simulated program.

    CFG structure (20 blocks, 30 edges):
    Block 0 (entry) -> Block 1 (byte[0] % 3 == 0)
                    -> Block 2 (byte[0] % 3 == 1)
                    -> Block 3 (byte[0] % 3 == 2)

    Block 1 -> Block 4, Block 5
    Block 2 -> Block 6, Block 7
    Block 3 -> Block 8, Block 9

    Block 4 -> Block 10, Block 11
    Block 5 -> Block 12
    Block 6 -> Block 13, Block 14
    Block 7 -> Block 15
    Block 8 -> Block 16, Block 17  (Block 17 = crash path 1 entry)
    Block 9 -> Block 18

    Block 10 -> Block 19 (exit)
    Block 11 -> Block 19
    Block 12 -> Block 19
    Block 13 -> Block 19
    Block 14 -> Block 15 (rare edge)
    Block 15 -> Block 19
    Block 16 -> Block 19
    Block 17 -> Block 19 (crash edge!)
    Block 18 -> Block 17 (crash path 2 entry, rare)
    Block 19 (exit, no outgoing)

    Target blocks: [17, 19]
    """
    blocks = [BasicBlock(i) for i in range(20)]

    edges = [
        # From entry block 0
        Edge(0, 0, 1),
        Edge(1, 0, 2),
        Edge(2, 0, 3),
        # From block 1
        Edge(3, 1, 4),
        Edge(4, 1, 5),
        # From block 2
        Edge(5, 2, 6),
        Edge(6, 2, 7),
        # From block 3
        Edge(7, 3, 8),
        Edge(8, 3, 9),
        # From block 4
        Edge(9, 4, 10),
        Edge(10, 4, 11),
        # From block 5
        Edge(11, 5, 12),
        # From block 6
        Edge(12, 6, 13),
        Edge(13, 6, 14, is_rare=True),
        # From block 7
        Edge(14, 7, 15),
        # From block 8
        Edge(15, 8, 16),
        Edge(16, 8, 17, is_rare=True),  # rare: requires specific bytes
        # From block 9
        Edge(17, 9, 18),
        # From block 10
        Edge(18, 10, 19),
        # From block 11
        Edge(19, 11, 19),
        # From block 12
        Edge(20, 12, 19),
        # From block 13
        Edge(21, 13, 19),
        # From block 14
        Edge(22, 14, 15, is_rare=True),
        # From block 15
        Edge(23, 15, 19),
        # From block 16
        Edge(24, 16, 19),
        # From block 17 (crash!)
        Edge(25, 17, 19, is_crash=True),
        # From block 18
        Edge(26, 18, 17, is_rare=True),  # rare path to crash
        # Additional edges for more complex paths
        Edge(27, 5, 4),   # back edge for loop
        Edge(28, 12, 6),  # back edge
        Edge(29, 16, 8),  # back edge
    ]

    target_blocks = [17, 19]

    program = SimulatedProgram(blocks, edges, entry_block=0,
                               target_blocks=target_blocks)
    return program


class CrashmeProgram:
    """Wrapper around SimulatedProgram with crashme-specific execution logic.

    Uses a more sophisticated execution model where specific byte sequences
    are needed to trigger certain paths.
    """

    def __init__(self):
        self.program = build_crashme()
        self.total_edges = len(self.program.edges)
        self.total_blocks = len(self.program.blocks)

    def execute(self, input_data: bytes) -> Tuple[Set[int], bool, float]:
        """Execute crashme with input-dependent path selection.

        Path selection logic:
        - Byte 0: selects initial branch (mod 3)
        - Byte 1: selects second-level branch (mod 2)
        - Byte 2+: selects deeper branches with specific conditions

        Crash path 1: byte[0]%3==2, byte[1]%2==0, byte[2] in [0x30..0x3F],
                       byte[3] in [0x80..0x9F]
          -> blocks 0,3,8,17,19 (crash edge 25)
        Crash path 2: byte[0]%3==2, byte[1]%2==1, byte[2]==0x4D,
                       byte[3]==0x5A, byte[4]%4==3
          -> blocks 0,3,9,18,17,19 (crash edge 25 via rare 26)
        """
        edges_hit = set()
        is_crash = False
        exec_time = 0.001  # base cost

        if len(input_data) == 0:
            return edges_hit, False, exec_time

        # Level 1: entry -> {1, 2, 3}
        b0 = input_data[0] if len(input_data) > 0 else 0
        branch1 = b0 % 3

        if branch1 == 0:
            edges_hit.add(0)  # 0->1
            current = 1
        elif branch1 == 1:
            edges_hit.add(1)  # 0->2
            current = 2
        else:
            edges_hit.add(2)  # 0->3
            current = 3

        exec_time += 0.001

        # Level 2
        b1 = input_data[1] if len(input_data) > 1 else 0
        branch2 = b1 % 2

        if current == 1:
            if branch2 == 0:
                edges_hit.add(3)  # 1->4
                current = 4
            else:
                edges_hit.add(4)  # 1->5
                current = 5
        elif current == 2:
            if branch2 == 0:
                edges_hit.add(5)  # 2->6
                current = 6
            else:
                edges_hit.add(6)  # 2->7
                current = 7
        elif current == 3:
            if branch2 == 0:
                edges_hit.add(7)  # 3->8
                current = 8
            else:
                edges_hit.add(8)  # 3->9
                current = 9

        exec_time += 0.001

        # Level 3
        b2 = input_data[2] if len(input_data) > 2 else 0
        b3 = input_data[3] if len(input_data) > 3 else 0
        b4 = input_data[4] if len(input_data) > 4 else 0
        b5 = input_data[5] if len(input_data) > 5 else 0

        if current == 4:
            if b2 % 2 == 0:
                edges_hit.add(9)   # 4->10
                edges_hit.add(18)  # 10->19
            else:
                edges_hit.add(10)  # 4->11
                edges_hit.add(19)  # 11->19
        elif current == 5:
            edges_hit.add(11)  # 5->12
            # Loop: if byte[3] is high, take back edge
            if b3 > 200:
                edges_hit.add(27)  # 5->4 back edge
                edges_hit.add(9)   # 4->10
                edges_hit.add(18)  # 10->19
            else:
                edges_hit.add(20)  # 12->19
        elif current == 6:
            if b2 % 8 == 7:  # rare condition (1/8 chance)
                edges_hit.add(13)  # 6->14 (rare)
                edges_hit.add(22)  # 14->15 (rare)
                edges_hit.add(23)  # 15->19
            else:
                edges_hit.add(12)  # 6->13
                edges_hit.add(21)  # 13->19
        elif current == 7:
            edges_hit.add(14)  # 7->15
            edges_hit.add(23)  # 15->19
        elif current == 8:
            # Crash path 1: requires byte[2] in [0x30..0x3F] AND byte[3] in [0x80..0x9F]
            if 0x30 <= b2 <= 0x3F and 0x80 <= b3 <= 0x9F:
                edges_hit.add(16)  # 8->17 (rare)
                edges_hit.add(25)  # 17->19 (CRASH!)
                is_crash = True
            else:
                edges_hit.add(15)  # 8->16
                # Loop back edge possibility
                if b3 > 200 and b4 > 200:
                    edges_hit.add(29)  # 16->8 back edge
                    edges_hit.add(15)  # 8->16 again
                edges_hit.add(24)  # 16->19
        elif current == 9:
            edges_hit.add(17)  # 9->18
            # Crash path 2: requires byte[2]==0x4D, byte[3]==0x5A, byte[4]%4==3
            if b2 == 0x4D and b3 == 0x5A and b4 % 4 == 3:
                edges_hit.add(26)  # 18->17 (rare)
                edges_hit.add(25)  # 17->19 (CRASH!)
                is_crash = True

        exec_time += 0.001 * len(edges_hit)
        return edges_hit, is_crash, exec_time

    def get_total_edges(self) -> int:
        return self.total_edges

    def get_crash_edges(self) -> Set[int]:
        return self.program.get_crash_edges()

    def get_rare_edges(self) -> Set[int]:
        return self.program.get_rare_edges()

    def get_target_blocks(self):
        return self.program.target_blocks

    def get_distances(self, target_blocks=None) -> Dict[int, float]:
        if target_blocks is None:
            target_blocks = self.program.target_blocks
        return self.program.get_shortest_distances(target_blocks)
