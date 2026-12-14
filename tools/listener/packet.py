"""Make a local blind queue for existing, consented, mono PCM16 WAVs."""
import argparse
import random
import shutil
import tempfile
import wave
from pathlib import Path
from review_state import file_digest, publish_once


def prepare(folder: Path, packet: Path, pilot: int, seed: int) -> None:
    paths = sorted(folder.glob("*.wav"))
    if packet.exists() or packet.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Use a new directory outside the audio source")
    if not 1 <= pilot <= len(paths) <= 99:
        raise ValueError("Require 1 to 99 WAVs and a pilot within that count")
    random.Random(seed).shuffle(paths)
    packet.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=packet.parent) as td:
        staging = Path(td) / "queue"
        (staging / "audio").mkdir(parents=True)
        cases = []
        for seq, src in enumerate(paths, 1):
            name = f"case-{seq:02d}"
            dest = staging / "audio" / (name + ".wav")
            shutil.copyfile(src, dest)
            with wave.open(str(dest), "rb") as audio:
                rate, n = audio.getframerate(), audio.getnframes()
                if (audio.getnchannels(), audio.getsampwidth(), audio.getcomptype()) != (1, 2, "NONE"):
                    raise ValueError("Expected mono PCM16")
                if not n or len(audio.readframes(n)) != 2 * n:
                    raise ValueError("Empty or truncated WAV")
            cases.append(dict(case=name, sample_rate=rate, audio_sha256=file_digest(dest),
                              cutoffs=[*range(rate * 4, n, rate * 2), n]))
        publish_once(staging / "queue.json", dict(pilot_count=pilot, cases=cases))
        staging.rename(packet)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("packet", type=Path)
    p.add_argument("--pilot", type=int, required=True)
    p.add_argument("--seed", type=int, required=True)
    a = p.parse_args()
    prepare(a.folder, a.packet, a.pilot, a.seed)
