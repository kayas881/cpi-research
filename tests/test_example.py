import runpy
from pathlib import Path

from cpi.replay import AudioPrefix, Decision


def test_readme_example():
    example = runpy.run_path(str(Path(__file__).parents[1] / "examples" / "causal_replay.py"))
    assert example["demo"]() == [(160, 320, True), (240, 480, False)]
    detect = example["detect"]
    assert detect(AudioPrefix(bytes(4000), 8000)) == Decision.HOLD
    assert detect(AudioPrefix(bytes(4000) + b"\x01\x00", 8000)) == Decision.INTERRUPT
