# Two controlled text datasets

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

Keep related rows in one problem group. The within-group prefix index is a record key, not an audio clock. Mechanical labels describe the controlled grammar. Neither package contains silver text, free generations, listener judgments, human speech, synthetic WAVs or benchmark records.
