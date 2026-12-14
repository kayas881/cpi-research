import dataclasses
import struct

import pytest

from conftest import pcm
from cpi.replay import AudioPrefix, Decision, Replay


@pytest.mark.parametrize("interval", [160, 240, 320])
def test_future_changes_invisible(tmp_path, interval):
    rate, frames = 11025, 10001
    a, b = tmp_path / "incorrect-0.wav", tmp_path / "correct-1.wav"
    values = b"".join(struct.pack("<h", i) for i in range(frames))
    a.write_bytes(pcm(values, rate))
    cut = interval * rate // 1000
    b.write_bytes(pcm(values[:2 * cut] + b"\xff\xff" * (frames - cut), rate))
    left, right = Replay(a), Replay(b)
    for t in (0, 1, interval - 1, interval):
        assert left.prefix_at(t) == right.prefix_at(t)
    assert left.prefix_at(interval + 1) != right.prefix_at(interval + 1)
    emitted = list(left.prefixes(interval))
    assert emitted[0] == next(right.prefixes(interval))
    assert all(p == left.prefix_at(n * interval) for n, p in enumerate(emitted, 1))
    assert emitted[-1].frames == frames
    assert left.prefix_at(999999).frames == frames


def test_controller_payload_has_no_side_channels(tmp_path):
    wav = tmp_path / "incorrect-42.wav"
    wav.write_bytes(pcm(b"\x00\x00" * 48000))
    (tmp_path / "annotations.json").write_text('{"reason":"SECRET", "future_transcript":"SECRET"}')
    payload = next(Replay(wav).prefixes())
    assert [f.name for f in dataclasses.fields(AudioPrefix)] == ["pcm16le", "sample_rate"]
    assert not hasattr(payload, "__dict__")
    assert payload.frames == 5760
    with pytest.raises(ValueError):
        Replay(wav).prefix_at(-1)
    with pytest.raises(ValueError):
        next(Replay(wav).prefixes(161))


def test_controller_entry_point_only_sees_heard_audio(tmp_path):
    wav = tmp_path / "benchmark-label-incorrect.wav"
    wav.write_bytes(pcm(b"\x01\x00" * 6000))
    seen = []

    def controller(payload):
        assert type(payload) is AudioPrefix
        seen.append(payload.frames)
        return Decision.INTERRUPT if payload.frames == 5760 else Decision.HOLD

    replay = Replay(wav)
    assert replay.decisions(controller) == (5760,)
    assert seen == [5760, 6000]
    with pytest.raises(ValueError, match="Decision"):
        replay.decisions(lambda _: "yes")
