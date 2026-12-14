"""One known marker, two observation schedules. No speech, model or network."""
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from cpi.deadlines import Opportunity
from cpi.replay import AudioPrefix, Decision, Replay


def detect(prefix: AudioPrefix) -> Decision:
    """A stand-in for a recognizer that can see only the current samples."""
    return Decision.INTERRUPT if any(prefix.pcm16le) else Decision.HOLD


def demo() -> list[tuple[int, int, bool]]:
    rate = 8000
    # A nonzero sample at 250 ms. The temporary test signal never leaves this scope.
    pcm = bytes(2 * (rate // 4)) + b"\x01\x00" + bytes(2 * (3 * rate // 4 - 1))
    with TemporaryDirectory() as temp:
        path = Path(temp) / "marker.wav"
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, rate, 0, "NONE", ""))
            out.writeframes(pcm)
        # All decisions are logged before the evaluator sees the deadline.
        log = {ms: Replay(path).decisions(detect, ms) for ms in (160, 240)}

    # Evidence at 250 ms, window [300, 500] ms. Assume zero detector latency.
    window = Opportunity(rate, evidence_end=2000, opens=2400, closes=4000)
    rows = []
    for interval, firings in log.items():
        first = firings[0]
        hit = window.fits(cutoff=first, ready=first, reserve_ms=100)
        rows.append((interval, first * 1000 // rate, hit))
    return rows


if __name__ == "__main__":
    for step, first_ms, hit in demo():
        print(f"{step} ms updates: first detection {first_ms} ms, {'hit' if hit else 'miss'}")
