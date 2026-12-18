"""Edge coverage bitmap (64KB shared memory simulation)."""

from typing import Set


MAP_SIZE = 65536  # 64KB bitmap


class CoverageBitmap:
    """Simulates AFL's coverage bitmap using a set of edge IDs.

    In real AFL, this is a 64KB shared memory region where each byte
    represents a hit count for an edge (hashed to bucket). We simplify
    to exact edge tracking for determinism.
    """

    def __init__(self):
        self.global_coverage: Set[int] = set()
        self.virgin_bits: Set[int] = set()  # edges never seen before

    def has_new_bits(self, edges: Set[int]) -> bool:
        """Check if the given edges contain any new coverage.

        Returns True if at least one edge has never been seen before.
        """
        new_edges = edges - self.global_coverage
        return len(new_edges) > 0

    def update(self, edges: Set[int]) -> Set[int]:
        """Update the global bitmap with new edges.

        Returns the set of newly discovered edges.
        """
        new_edges = edges - self.global_coverage
        self.global_coverage.update(edges)
        self.virgin_bits.update(new_edges)
        return new_edges

    def get_coverage_count(self) -> int:
        """Return the number of unique edges covered so far."""
        return len(self.global_coverage)

    def get_coverage_percentage(self, total_edges: int) -> float:
        """Return coverage as a percentage of total edges."""
        if total_edges == 0:
            return 0.0
        return len(self.global_coverage) / total_edges * 100.0

    def reset(self):
        """Reset the bitmap to empty state."""
        self.global_coverage.clear()
        self.virgin_bits.clear()
