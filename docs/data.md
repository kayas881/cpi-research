# CPI datasets

[Synthetic Reasoning](https://huggingface.co/datasets/kayas/cpi-synthetic-reasoning) · [Causal Semantic Evaluation](https://huggingface.co/datasets/kayas/cpi-causal-semantic-evaluation)

Use Python 3.11 with `datasets==3.6.0` and `pyarrow==20.0.0`. Record the exact dataset commit in any analysis and supply it as `revision=` to pin the Hub download.

## Synthetic Reasoning

[Hub repository](https://huggingface.co/datasets/kayas/cpi-synthetic-reasoning). The 1,240 scripts cover 124 problems. Each sibling carries one state per whitespace token. The five original splits are development, validation, group_test, construction_test and source_test.

```python
from datasets import load_dataset

scripts = load_dataset("kayas/cpi-synthetic-reasoning", split="development")
assert len(scripts) == 600
```


```python
row = scripts[0]
for state in row["trace"]:
    prefix = " ".join(row["text"].split()[:state["end"]])
    print(prefix)  # Only this string belongs in the extractor.
```

## Causal Semantic Evaluation

[Hub repository](https://huggingface.co/datasets/kayas/cpi-causal-semantic-evaluation). The dev split has 360 rows across 20 groups. The final split has 1,080 rows across 60 groups. Both have been inspected. The full scripts, group ID, act, solution and other labels stay with the evaluator.

```python
from datasets import load_dataset

prefixes = load_dataset("kayas/cpi-causal-semantic-evaluation", split="final")
assert len(prefixes) == 1080
```


```python
active = sum(act in {"assert", "correct"} for act in prefixes["act"])
assert active == 448
observed_text = prefixes[0]["text"]
```

## Offline loading

Save the two dataset folders side by side under their repository names. Run the following from their parent directory. This path needs no Hub connection.

```python
from datasets import load_dataset

scripts = load_dataset("parquet", data_files={
    "development": "cpi-synthetic-reasoning/data/development.parquet"
}, split="development")
prefixes = load_dataset("parquet", data_files={
    "final": "cpi-causal-semantic-evaluation/data/final.parquet"
}, split="final")
assert (len(scripts), len(prefixes)) == (600, 1080)
```

Keep related rows in one problem group. The within-group prefix index is a record key, not an audio clock. Mechanical labels describe the controlled grammar. Neither text package contains silver text, free generations, listener judgments, human speech, synthetic WAVs or benchmark records.

## Speech collections

[CPI Human Speech](https://huggingface.co/datasets/kayas/cpi-human-speech) includes 48 primary recordings across 12 problem groups. Four reserved retakes share one of those groups. Keep all siblings together. Never borrow a review from a different take. One speaker read all prompts.

```python
from datasets import load_dataset

takes = load_dataset("kayas/cpi-human-speech", split="primary")
assert len(takes) == 48
row = takes[0]
review = next(v for v in row["reviews"] if v["selected"])
first = review["prefixes"][0]
prefix = row["audio"]["array"][:first["cutoff_frame"]].copy()
```

Use `datasets[audio]==3.6.0` and `pyarrow==20.0.0` on Python 3.11. Pass only the audio prefix and sampling rate to a causal system. The 245 selected prefix judgments include 48 terminal observations. Five original reviews remain alongside their whole replacements. Later transcripts and event timing are retrospective.

**Synthetic speech.** The original 144 recordings remain withheld while rights in generated audio are reviewed. The fit, calibration and evaluation partitions comprise 72, 24 and 48 files. Each partition uses a different built-in eSpeak NG voice. The two controlled text collections above follow separate designs.

## Data availability

The [v0.1.0 report](../paper/report.pdf) records the scope at initial publication. Subsequent contributor permissions allow the human WAVs, transcripts, judgments and event intervals to be shared under CC BY 4.0. No result or original selection changed. Raw session logs, identity records, private notes, model traces, fitted probes and benchmark material remain excluded. See the [reproduction boundary](reproduce.md#reproduction-boundary).
