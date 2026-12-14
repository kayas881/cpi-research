import sys
from pathlib import Path

import pytest

from cpi.deadlines import Opportunity, count_hits
from cpi.generation.engine import grade
from cpi.generation.design import config

sys.path.insert(0, str(Path(__file__).parents[1] / "tools" / "listener"))
from review_state import publish_once, load, seconds_to_frame


def test_deadlines():
    window = Opportunity(48000, 48000, 84000, 96000)
    assert window.fits(48000, 86400, 200)
    assert not window.fits(47999, 86400, 200)
    assert not window.fits(48000, 86401, 200)
    assert not window.fits(48000, None, 200)
    assert count_hits([(window, [(48000, 48500), (50000, 55000)]), (window, [])], 200) == (1, 2)
    with pytest.raises(ValueError):
        window.fits(48000, 40000, 0)


def test_tiers_and_config():
    assert config()["engine"]["development"] == 60
    assert grade({}, "same", None)[0] == "unverified"


def test_immutable_seal(tmp_path):
    f = tmp_path / "private" / "seal.json"
    publish_once(f, {"v": 1})
    with pytest.raises((FileExistsError, ValueError)):
        publish_once(f, {"v": 2})
    assert load(f) == {"v": 1}
    assert seconds_to_frame("0.25", 48000) == 12000
