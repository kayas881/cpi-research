"""Offline decisions on original WAV frame boundaries. No official MIB scores."""
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ErrorSpan:
    start_frame: int
    end_frame: int
    source: str
    clock: str = "original_wav"


@dataclass(frozen=True, slots=True)
class Observation:
    """A complete replay trace, scored only after the controller has finished."""
    incorrect: bool
    sample_rate: int
    total_frames: int
    interrupt_frames: tuple[int, ...] = ()
    span: ErrorSpan | None = None
    detected_error: bool | None = None
    correction_valid: bool | None = None
    audible_frame: int | None = None
    audible_measurement_source: str | None = None


def classify(obs: Observation) -> str:
    if (type(obs.sample_rate) is not int or type(obs.total_frames) is not int
            or obs.sample_rate <= 0 or obs.total_frames <= 0):
        raise ValueError("Invalid audio dimensions")
    if any(type(t) is not int or not 0 <= t <= obs.total_frames for t in obs.interrupt_frames):
        raise ValueError("Decisions must lie on the replay clock")
    t = min(obs.interrupt_frames, default=obs.total_frames)
    if obs.audible_frame is not None and (
            type(obs.audible_frame) is not int or not obs.interrupt_frames
            or obs.audible_frame < min(obs.interrupt_frames)
            or not (obs.audible_measurement_source or "").strip()):
        raise ValueError("Audible onset requires a measurement source and a preceding decision on the same clock")
    span = obs.span
    if span and (type(span.start_frame) is not int or type(span.end_frame) is not int
                 or not obs.incorrect or not span.source.strip() or span.clock != "original_wav"
                 or not 0 <= span.start_frame <= span.end_frame <= obs.total_frames):
        raise ValueError("Invalid original-clock error span")
    if not obs.incorrect:
        return "false_interruption" if t < obs.total_frames else "quiet"
    if t == obs.total_frames:
        return "missed"
    if span is None:
        return "timing_unscored"
    if t < span.start_frame:
        return "premature"
    if t <= span.end_frame + 10 * obs.sample_rate:
        return "timely"
    return "late"


def ratio(n: int, d: int) -> dict:
    return {"n": n, "denominator": d, "rate": n / d if d else None}


def summarize(observations: Iterable[Observation]) -> dict:
    counts: Counter = Counter()
    correct = incorrect = spans = detected = detection_labels = valid = judged = 0
    delays: list[float] = []
    for obs in observations:
        counts[classify(obs)] += 1
        incorrect += obs.incorrect
        correct += not obs.incorrect
        spans += obs.span is not None
        if obs.incorrect and obs.detected_error is not None:
            detection_labels += 1
            detected += obs.detected_error
        if obs.correction_valid is not None:
            judged += 1
            valid += obs.correction_valid
        if obs.audible_frame is not None:
            delays.append((obs.audible_frame - min(obs.interrupt_frames)) / obs.sample_rate)
    return {"protocol": "cpi_offline_original_clock_v1", "outcomes": dict(counts),
            "incorrect": incorrect, "correct": correct, "span_coverage": ratio(spans, incorrect),
            "timely_decision": ratio(counts["timely"], incorrect - counts["timing_unscored"]),
            "false_interruption": ratio(counts["false_interruption"], correct),
            "error_detection": ratio(detected, detection_labels),
            "correction_accuracy": ratio(valid, judged),
            "measured_decision_to_audible_s": {"n": len(delays),
                                               "mean": sum(delays) / len(delays) if delays else None}}
