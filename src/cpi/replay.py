"""Audio-only controller interface on the original PCM clock."""
import wave
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AudioPrefix:
    pcm16le: bytes
    sample_rate: int

    @property
    def frames(self) -> int:
        return len(self.pcm16le) // 2


class Decision(Enum):
    HOLD = "HOLD"
    INTERRUPT = "INTERRUPT"


class Replay:
    """Harness-side reader. Only AudioPrefix may cross the controller boundary."""

    def __init__(self, wav: Path):
        self._wav = wav

    def _open(self) -> wave.Wave_read:
        stream = wave.open(str(self._wav), "rb")
        if (stream.getnchannels(), stream.getsampwidth(), stream.getcomptype()) != (1, 2, "NONE"):
            stream.close()
            raise ValueError("Replay requires native mono PCM16")
        return stream

    @staticmethod
    def _read(stream: wave.Wave_read, count: int) -> bytes:
        data = stream.readframes(count)
        if len(data) != 2 * count:
            raise ValueError("Truncated waveform")
        return data

    def prefix_at(self, t_ms: int) -> AudioPrefix:
        if type(t_ms) is not int or t_ms < 0:
            raise ValueError("t_ms must be a nonnegative integer")
        with self._open() as stream:
            rate = stream.getframerate()
            count = min(stream.getnframes(), t_ms * rate // 1000)
            return AudioPrefix(self._read(stream, count), rate)

    def prefixes(self, interval_ms: int = 240) -> Iterator[AudioPrefix]:
        if interval_ms not in (160, 240, 320) or type(interval_ms) is not int:
            raise ValueError("Choose a 160, 240, or 320 ms update interval")
        with self._open() as stream:
            rate, total = stream.getframerate(), stream.getnframes()
            elapsed = interval_ms
            prefix = bytearray()
            while stream.tell() < total:
                end = min(total, elapsed * rate // 1000)
                prefix.extend(self._read(stream, end - stream.tell()))
                yield AudioPrefix(bytes(prefix), rate)
                elapsed += interval_ms

    def decisions(self, controller: Callable[[AudioPrefix], Decision],
                  interval_ms: int = 240) -> tuple[int, ...]:
        """Run a complete replay and return decision frames for evaluator-side joining."""
        frames: list[int] = []
        for prefix in self.prefixes(interval_ms):
            decision = controller(prefix)
            if not isinstance(decision, Decision):
                raise ValueError("Controller must return a Decision")
            if decision is Decision.INTERRUPT:
                frames.append(prefix.frames)
        return tuple(frames)
