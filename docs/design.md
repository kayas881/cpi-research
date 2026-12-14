# How the clocks and labels meet

![Current audio is decoded, parsed and logged. Only the evaluator joins stored listener judgments and event windows to the log.](../figures/architecture.png)

A packet carries the available samples. Its last sample defines a cutoff. The machine can use that update only after processing has finished. The evaluator joins those clocks to the evidence interval and the listener's intervention window after replay.

The tested streaming path consumed only new audio. Earlier Qwen runs repeatedly decoded complete prefixes and captured encoder features. Their service, cadence and revision statistics are not interchangeable.

## Where the state machine waited

A speculative calculation can run when both operands and the relation are available. A candidate answer remains separate from what the speaker has said. The state machine may hold a number open or reuse an unchanged interpretation. A revised transcript can clear a pending claim. It cannot remove an earlier decision from the log.

The pre-end log contained 1,103 waits, 467 reuses, 60 abstentions, eight accepts and five unresolved escalations. Nine reuses retained the open-number reason. The implementation had no independent pause timer. Repeated text therefore cannot establish that a person was silent.

Of 1,128 changes, none revoked earlier raw characters. In 359 transitions the previous whitespace-token sequence ceased to be a prefix. Extending an unfinished word is one explanation. Neither measure proves numerical stability.

## Two paths through the toolkit

```mermaid
flowchart LR
  A[Problem specification] --> B[Sibling scripts]
  B --> C[Same-prefix check]
  C --> D[Prefix text]
  C --> E[Reference state]
  D --> F[Extractor under test]
  F --> G[Evaluator]
  E --> G
```

The generator groups before rendering. Two sibling scripts that share an identical prefix must assign the same current state to it. The reference compiler tracks the last endorsement, clears it on withdrawal and treats a quoted number separately. A generator's intended act is insufficient to certify free prose.

The audio path uses `cpi.replay.Replay` to expose a frozen prefix object and `cpi.deadlines` to check a previously qualified result against frame boundaries. The latter is a small public adaptation of the timing rule. It contains no recognizer or arithmetic model.

The engineering release omits private blocking keys, actual review sessions, model servers, generated model completions, calibration objects and experiment launchers. The [reproduction guide](reproduce.md) gives the exact boundary.
