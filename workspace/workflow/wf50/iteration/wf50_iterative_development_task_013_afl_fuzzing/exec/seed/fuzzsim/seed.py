"""TestCase dataclass for fuzzing seeds/corpus entries."""

from dataclasses import dataclass, field
from typing import Set


@dataclass
class TestCase:
    """Represents a test case (seed) in the fuzzing queue."""

    data: bytes
    coverage: Set[int] = field(default_factory=set)
    exec_time: float = 0.0
    is_crash: bool = False
    depth: int = 0
    fuzz_count: int = 0  # how many times this seed has been fuzzed
    was_fuzzed: bool = False
    is_favored: bool = False
    times_chosen: int = 0  # number of times selected for fuzzing
    creation_time: int = 0  # iteration when this was added to queue
    unique_edges: Set[int] = field(default_factory=set)  # edges only this TC covers

    def __hash__(self):
        return hash(id(self))

    def __eq__(self, other):
        return self is other

    @property
    def size(self) -> int:
        """Return the size of the test case data in bytes."""
        return len(self.data)

    def copy(self) -> 'TestCase':
        """Create a shallow copy of this test case."""
        return TestCase(
            data=self.data,
            coverage=set(self.coverage),
            exec_time=self.exec_time,
            is_crash=self.is_crash,
            depth=self.depth,
            fuzz_count=self.fuzz_count,
            was_fuzzed=self.was_fuzzed,
            is_favored=self.is_favored,
            times_chosen=self.times_chosen,
            creation_time=self.creation_time,
            unique_edges=set(self.unique_edges),
        )
