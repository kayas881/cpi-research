# Causal Proactive Intervention

Can a voice assistant verify a spoken arithmetic mistake while there is still time to speak? Waiting for a complete transcript can miss the moment. Acting on the first number risks interrupting a quotation, a partly spoken number or a self-correction.

On 48 scripted recordings from one speaker, the streaming recognizer used **51 ms of processing per second of audio**. With 200 ms reserved to start feedback, a number matching the listener’s reference appeared anywhere in the transcript in just **3 of 11** opportunities. No matching error was verified and accepted in time. Two opportunities lacked a supported numerical reference.

The live design failed its timing gate. The repository preserves the [technical report](paper/report.pdf), [evaluation protocol](docs/protocol.md), [aggregate results](docs/results.md) and [Python tools](docs/reproduce.md) for replay, annotation and controlled arithmetic.

**Speech data** · [CPI Human Speech](https://huggingface.co/datasets/kayas/cpi-human-speech) · [Listening judgments and timing](docs/data.md#speech-collections)

**Controlled text** · [Synthetic Reasoning](https://huggingface.co/datasets/kayas/cpi-synthetic-reasoning) · [Causal Semantic Evaluation](https://huggingface.co/datasets/kayas/cpi-causal-semantic-evaluation) · [Load the text](docs/data.md)

<details>
<summary>Load both collections from the Hub</summary>

```python
from datasets import load_dataset

scripts = load_dataset("kayas/cpi-synthetic-reasoning", split="development")
prefixes = load_dataset("kayas/cpi-causal-semantic-evaluation", split="final")
assert (len(scripts), len(prefixes)) == (600, 1080)
```

For offline use, follow the [local Parquet example](docs/data.md#offline-loading).

</details>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/deadlines-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="figures/deadlines.png">
  <img src="figures/deadlines.png" alt="At a 200 ms reserve, 8 of 11 reference windows qualified, 4 with recognition service removed, 3 with queued service and none with an accepted error.">
</picture>

*The continuous reference assumes immediate access to a supported value. The recognition curves count even an unrelated mention. Each point uses the same eleven opportunities.* [Source counts](results/deadlines.csv)

## Replay one signal on two clocks

A marker appears at 250 ms. A detector sees only the samples delivered so far. The evaluator checks whether the first detection leaves 100 ms to act before a 500 ms deadline. Run from the repository root with Python 3.11.

```sh
python -m pip install -e .
python examples/causal_replay.py
```


```text
160 ms updates: first detection 320 ms, hit
240 ms updates: first detection 480 ms, miss
```

Both runs use the same temporary signal and zero detector latency. The second detector sees the marker before the deadline, with only 20 ms left. The [example](examples/causal_replay.py) tests the timing contract without speech or model weights.

The [reproduction guide](docs/reproduce.md) separates what you can recompute from what requires restricted recordings or historical model outputs. It also covers the local listening interface and controlled text engine.

[System design](docs/design.md) · [Release notes](CHANGELOG.md) · [Cite the software](CITATION.cff) · [Cite the report](paper/cite.bib)

[Ayan Salmani](https://github.com/kayas881) · Independent Researcher, India

[MIT](LICENSE) covers the original software and its usage instructions. The human speech collection and both controlled text packages are separately licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Report and figure rights are reserved.

Research engineering, analysis checks and drafting used AI assistance. [Scope and disclosure](docs/protocol.md#scope-and-disclosure)
