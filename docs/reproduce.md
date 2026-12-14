# Local reproduction

Use CPython 3.11 from the repository root. The core package uses the standard library. A clean environment avoids importing a historical checkout with the same package name.

```sh
python -m venv .venv
# Activate with .venv\Scripts\activate on Windows or source .venv/bin/activate on POSIX
python -m pip install -e ".[test,figures]"
python -m pytest -q
python tools/figures.py
```

The tests check prefix truncation, evaluator classifications, immutable seals, clock units and deadline boundaries. The figures read the two aggregate CSVs, without reloading audio or model weights. The curves are discrete sensitivity checks. Do not interpolate a recommended reserve between them.

## Reproduction boundary

| Question | What v0.2.0 supports | What remains unavailable |
| --- | --- | --- |
| Does a later update miss an otherwise reachable deadline? | Run `python examples/causal_replay.py` with the embedded marker and test frame boundaries. | This small fixture measures no ASR or model performance. |
| Are the text partitions and references consistent? | Recount groups, sibling scripts, trace lengths, states and active targets in the two Parquet packages. | No claim of a fresh held-out test after inspecting these labels. |
| Can the paper figures be rebuilt? | Redraw both plots from the bundled CSVs. The architecture diagram is drawn from the documented design. | The CSVs have already been aggregated. They cannot reproduce the bootstrap, leave-one-group-out analysis or per-case scoring. |
| Can the extractor comparison be rerun? | Evaluate another extractor on the same text with the documented target definitions. | The original candidate implementations, model outputs, runtime, prompt cache and per-row predictions are outside the release. |
| Can human timing or acoustic transfer be verified independently? | Inspect [human audio and reviews](data.md#speech-collections), replay the cutoffs and count annotated timing windows. | Historical ASR hypotheses and execution logs, synthetic speech, fitted probes and calibration records remain withheld. The original model runs cannot be reconstructed from these materials alone. |

The historical benchmark alignment pilot is outside this distribution. Neither the held-out benchmark nor its derivatives are needed to run the public tests.

## Replay and timing

```python
from pathlib import Path
from cpi.replay import Replay
from cpi.deadlines import Opportunity

prefix = Replay(Path("local.wav")).prefix_at(2000)
assert prefix.frames <= 2 * prefix.sample_rate
# Illustrative frame arithmetic only, unrelated to the study participants
window = Opportunity(rate=48000, evidence_end=48000, opens=84000, closes=96000)
assert window.fits(cutoff=48000, ready=86400, reserve_ms=200)
```

Use a mono PCM16 WAV. Pass only the prefix to the component being evaluated. Do not send the second half of the example to it. For a family of windows, `count_hits` takes one stream of qualified (cutoff, ready) pairs per opportunity. Empty streams remain in the denominator.

## Listener workflow

The Tk application needs a Python installation with Tk, PortAudio and a working playback device. On Linux install the platform Tk and PortAudio packages first. Work locally in a protected directory. The parent of the output packet must already be trusted. Use existing WAVs for which you have permission, with no answers in embedded metadata. A queue hides filenames. It does not anonymize voices.

```sh
python -m pip install -e ".[listen]"
python tools/listener/packet.py local_wavs packet --pilot 8 --seed 20261206
python tools/listener/review.py --packet packet --sessions sessions --reviewer r01 --role independent --stage pilot
```

Choose a pilot count between one and the number of files, at most 99 WAVs per packet. Use a volume supporting hard links for the session records. The packet is a local copy containing all the audio. Give the listener access only through the program during review. After the pilot is complete, use the same arguments with `--stage full`. Existing seals resume automatically. Do not include retakes in the primary packet.

At a cutoff, record what is audible. A word crossing the boundary may be completed later. Use unclear for indistinct speech and incomplete for an unfinished assertion. Silence leaves a previous claim in place. Mark help and prior exposure honestly. Seal only after checking the entry. A completed case moves to a separate whole-take pass for revised words and timing. A correction must never rewrite an earlier seal. The application is a research aid, not a secure access-control system.

## Controlled examples

`cpi.generation.design` defines the problem and group identity. `EnglishMath` supplies the controlled variants. `trace` attaches one state to each completed whitespace token. To inspect the code path without generating data, import the modules and read the saved settings.

```python
from cpi.generation.design import config, Problem
from cpi.generation.math_domain import EnglishMath
from cpi.generation.engine import generate, trace

settings = config()["engine"]
print(settings["language"], settings["seed"])
```

For a separately authorized corpus, call `generate(EnglishMath(), problems, "en")` with a screened list of Problem objects. The engine validates variants and checks shared prefixes. It does not perform the private holdout screen. Nothing produced by a fresh call should be represented as a frozen evaluation split. Use the distributed Parquet records for comparison when available.

## Report build

Run `tectonic report.tex` inside `paper/` with the sibling figure directory present. The first run may download TeX dependencies. Bibliographic sources and links are in [references.bib](../paper/references.bib).
