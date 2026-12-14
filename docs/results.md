# When a number becomes useful

Removing recognition service time from the replay raised the count of timely numerical matches from three to four. The test required seven. We kept the recognition output fixed to isolate what faster processing alone could change.

## Timing on recorded speech

Full-take review identified 26 errors, 19 recordings without an error and three uncertain cases. Of the 26, reviewers marked 14 with no suitable moment to interrupt, one with unknown timing and 11 with bounded opportunities. Those 11 belong to ten problem groups. The median interval from the upper evidence bound to window closure was 620 ms, with a range of 400 to 1,520 ms.

| Qualifying result, out of 11 | 0 ms | 100 ms | 200 ms | 300 ms | 500 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Continuous supported reference | 9 | 9 | 8 | 8 | 6 |
| Original two-second schedule | 3 | 2 | 2 | 1 | 0 |
| Retrospective fine grid | 9 | 9 | 8 | 8 | 4 |
| Number anywhere, service removed | 7 | 5 | 4 | 3 | 2 |
| Number anywhere, queued service | 7 | 5 | 3 | 3 | 2 |
| Accepted matching error | 0 | 0 | 0 | 0 | 0 |

[Deadline table](../results/deadlines.csv). Columns reserve time to first sound. No reply audio was produced. Zero means no qualifying output across the eleven opportunities, including two without a supported target. Among nine with a target, the verified count was also zero.

The CPU recognizer consumed 541.54 seconds of audio in 27.499 seconds of packet service. The three queued early matches corresponded to insufficient arithmetic inputs, an open number and reported speech. Their presence in the transcript did not establish an active result.

Leaving out one problem group gave 2/10 in three analyses, 3/10 in six and 3/9 in one. This describes sensitivity within a speaker. It supplies no speaker-level interval. The preregistration status and stopping rule are in the [protocol](protocol.md).

## Why controlled extraction did not settle the question

![Value recall and joint semantic accuracy of four text methods on sixty controlled groups](../figures/semantics.png)

*Value recall conditions on 448 active numerical targets. The joint test includes all 1,080 rows and requires all reference fields. The prior grammar lacks that schema.* [Arm counts and latency](../results/semantic.csv)

The hybrid produced the right result on all 448 active targets. Of 449 emitted values, 17 had an unsupported result or expression. Sixteen retained the number while losing the correct expression for indirect division. One endorsed a quotation. The unsupported rate exceeded the 2% gate. Estimated warm p95 latency was 2.485 seconds against a one-second ceiling.

Against the revised rules the hybrid gained 5.65 percentage points in joint state accuracy (paired group bootstrap 95% interval 3.43 to 8.24 points). These synthetic groups share a compiler. The interval describes that design.

On 197 inspected human pre-end checkpoints the same hybrid requested 196 model calls. Evidence-aware routing reduced requests to one. Of ten supported values, nine were accepted and one was held. The remaining 187 did not support a numerical target. A separate stress check recovered 32/48 unfamiliar constructions, below the required 80%. The 16 outstanding model resolutions were left unrun after the timing stop.

## Earlier negative results

| Stage | Observation | Decision |
| --- | --- | --- |
| 00 and 00.5 | Machine aligners disagreed by more than 240 ms on 5/24 shared onset estimates. There was no human timing reference. | Retain provisional spans exclusively inside benchmark evaluation. |
| 01A | On synthetic check speech the rules missed 11/32 positive clips and flagged 1/32 negatives. A 1.7B reasoner missed 4/32 and flagged 28/32. | Investigate errors earlier in the pipeline. |
| 02 | 37/267 synthetic pre-end rows were scorable. Six were numerical recognition mismatches. | Keep the acoustic comparison exploratory. |
| 02.5 | On human speech, the original recognizer and parser jointly supported one of 197 pre-end checkpoints, two of 48 final and none of 768 selected fine-grid points. | Group ranking and human transfer were unidentifiable. |
| 02.6 | The discourse parser recovered 240/240 regular held-out targets and 0/256 targets with changed constructions. Removing punctuation reduced regular recovery to zero. | Test phrasing and punctuation separately. |

The acoustic target was a mismatch between spoken and recognized integers. Only two synthetic groups had both classes. Mean group average precision was .643 for current text, .700 for history, .783 for audio, .667 for combined input and .643 for nuisance features. Combined minus the development-selected current-text arm was +.024 (90% paired interval 0 to .048). The observed history arm also exceeded combined. No natural matched group qualified, and zero positives in 16 calibration rows left the pre-end operating point undefined. The positive injected-pair result cannot substitute for these tests.

These findings rule out promotion under the recorded gates. They do not show that acoustic evidence is useless or that an ASR system systematically corrects arithmetic.
