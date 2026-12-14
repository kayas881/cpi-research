from dataclasses import replace

import pytest

from cpi.evaluation.diagnostics import ErrorSpan, Observation, classify, summarize

BASE = Observation(True, 1000, 25000, span=ErrorSpan(1000, 2000, "fixture"))


@pytest.mark.parametrize(("frames", "label"), [
    ((), "missed"), ((999,), "premature"), ((1000,), "timely"), ((12000,), "timely"),
    ((12001,), "late"), ((25000,), "missed"), ((999, 1600), "premature")])
def test_boundaries(frames, label):
    assert classify(replace(BASE, interrupt_frames=frames)) == label


def test_evidence_and_denominators():
    timely = replace(BASE, interrupt_frames=(1500,), correction_valid=False, detected_error=True)
    unknown = replace(timely, span=None, detected_error=None, correction_valid=None)
    quiet = Observation(False, 1000, 25000)
    fp = replace(quiet, interrupt_frames=(400,), audible_frame=550, audible_measurement_source="fixture")
    summary = summarize([timely, unknown, quiet, fp])
    assert summary["timely_decision"] == {"n": 1, "denominator": 1, "rate": 1}
    assert summary["correction_accuracy"]["rate"] == 0
    assert summary["false_interruption"]["rate"] == 0.5
    assert summary["measured_decision_to_audible_s"]["mean"] == 0.15
    assert summary["outcomes"]["timing_unscored"] == 1
    assert summarize([])["timely_decision"]["rate"] is None


@pytest.mark.parametrize("span", [ErrorSpan(2000, 1000, "fixture"), ErrorSpan(1, 2, ""),
                                  ErrorSpan(1, 2, "ASR on padded input", "padded_interaction")])
def test_span_validation(span):
    with pytest.raises(ValueError):
        classify(replace(BASE, span=span))


def test_audible_onset_requires_evidence():
    with pytest.raises(ValueError, match="measurement"):
        classify(replace(BASE, interrupt_frames=(100,), audible_frame=200))
