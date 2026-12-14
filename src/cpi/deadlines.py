"""Evaluator-side timing. Never send opportunities or labels to the recognizer."""
from dataclasses import dataclass
from collections.abc import Iterable


@dataclass(frozen=True)
class Opportunity:
    rate: int
    evidence_end: int
    opens: int
    closes: int

    def __post_init__(self) -> None:
        if self.rate <= 0 or min(self.evidence_end, self.opens) < 0 or self.opens > self.closes:
            raise ValueError("Invalid clock or interval")

    def fits(self, cutoff: int, ready: int | None, reserve_ms: int) -> bool:
        """Check one already-qualified result, on the original sample clock."""
        if reserve_ms < 0 or (ready is not None and ready < cutoff):
            raise ValueError("Negative reserve or impossible result time")
        if ready is None or cutoff < self.evidence_end:
            return False
        return max(1000 * self.opens, 1000 * ready + self.rate * reserve_ms) <= 1000 * self.closes


def count_hits(cases: Iterable[tuple[Opportunity, Iterable[tuple[int, int | None]]]],
               reserve_ms: int) -> tuple[int, int]:
    """Supply eligible updates for each opportunity. An empty stream stays in N."""
    hits = total = 0
    for window, updates in cases:
        total += 1
        hits += any(window.fits(cutoff, ready, reserve_ms) for cutoff, ready in updates)
    return hits, total
