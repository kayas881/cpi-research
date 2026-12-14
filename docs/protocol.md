# Evaluation protocol

This is a public account of the frozen tests. The sequence of feasibility gates was internal. There was no public preregistration. The human cohort was already familiar when the final streaming gate was set.

## What counts as an opportunity

Each primary recording is the earliest accepted take of a prompt. Siblings share a problem group. One person read 48 prompts in 12 groups. Four additional takes from one group were reserved and have no equivalent independent reviews. They do not contribute to the human analysis.

Listeners recorded cumulative interpretations at 4, 6, 8, 10, 12 and 14 seconds whenever strictly before the end, plus a final seal. They could replay only the available prefix. The interface carried transcript text forward and kept earlier seals immutable. The script and model outputs were hidden. Separate full-recording review recorded revised words, claims and intervals. Help, exposure and role addenda were kept apart from the original session. The eligible set used 43 original and five replacement whole reviews. Listener independence rests on declarations. The replacements cannot estimate inter-rater reliability.

The secondary grid sampled every 240 ms within 720 ms of bounded critical-event endpoints, excluding intervention intervals and EOF. It used completed events for reference. Its 50 supported values came from 23 recordings. It cannot provide extra blinded observations.

## Timing gate

Let the upper endpoint of sufficient evidence be E and the feedback interval be [L, U]. Use original recording frames. For each eligible update at cutoff f with ready frame F and assumed reserve d in milliseconds, require

```text
f >= E
F >= f
max(1000 * L, 1000 * F + sample_rate * d) <= 1000 * U
```

Count at most one hit per opportunity. Empty streams and unsupported targets remain in the overall denominator. A prepared response can wait until L. The timing analysis gives credit for any qualifying hit, even one that might later be invalidated. A missing window is outside the opportunity set, distinct from failing to meet a deadline.

Use the English [June 2023 Zipformer transducer](https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-en-2023-06-26/tree/672fbf1b30579d6585301139bb363f42a0ad4a24), INT8, Sherpa-ONNX 1.13.3, greedy decoding and two CPU threads. Feed native 20 ms packets, one state per recording, no hints, endpoint reset, padding or final flush. Start each packet no earlier than arrival or the preceding completion. No device latency or concurrent generation is included. Recognition is warm.

The permissive test searches the current transcript's integer inventory. The strict check also requires an accepted active match and an independently false arithmetic relation. Neither establishes that the intended expression was interpreted exactly. Before further semantic inference, the gate required at least 8/11 permissive hits with zero reserve and 7/11 with 200 ms reserved. Failure stopped the investigation.

## Earlier gates

**Speech probes.** Split 24 synthetic groups into 12 fit, four calibration and eight evaluation groups. Use six variants per group. Fit scaling, acoustic reduction and balanced logistic regression on fit data. Select layers and pooling there. Reserve calibration for thresholds. Macro-average AP only over groups with both classes. Require .05 improvement over the strongest non-acoustic comparator, paired support excluding zero, positive matched direction across at least four groups and no increase in false alarms at the frozen operating point. The human comparison must also report the original selected arm. A missing threshold leaves this gate unresolved.

**Semantic extraction.** Freeze the reference compiler before comparison. Preserve both punctuation renderings. Collapse duplicate requests within each group and punctuation condition. Only asserted or corrected values count as active. Compare the current result and the entire expression separately. Require precision at least 97%, recall at least 85%, novel and unpunctuated recall at least 80% each, act macro F1 at least .85, correction accuracy at least 90%, unsupported rate at most 2%, premature rate at most 3% and no observed causality violation. The hybrid additionally had call, accuracy, cost and p95 constraints. Its failures on unsupported claims and p95 alone ruled out promotion.

## Scope and disclosure

Model Interruption Bench was reserved for evaluation. No benchmark examples, alignments, examples derived from solutions or raw predictions are distributed. No CPI controller was evaluated on MIB. The 5% false-interruption budget was never established.

Ayan Salmani directed the independent study in India and made the final experimental decisions. The project received no dedicated funding. It used personal hardware, AI subscriptions and available free or student computing resources. The author declares no competing interests.

The speaker and all reviewers were adults. At v0.1.0 they authorized aggregate reporting and anonymous contribution descriptions only. The project owner subsequently confirmed permission from all contributors, including replacement reviewers, to share the recordings and individual listening judgments under CC BY 4.0. See [data availability](data.md#data-availability). Formal review requirements were never assessed. No ethics approval, waiver or exemption was obtained.

OpenAI Codex, ChatGPT and Anthropic Claude assisted with planning, software implementation, literature review, analysis checks and drafting. Humans provided speech and listening judgments. Case-specific assistance affected some retrospective reviews. The original declarations were retained and whole reviews replaced where required.
