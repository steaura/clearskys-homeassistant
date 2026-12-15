"""Parsing the tonight answer."""
import pytest

from custom_components.clearskys.api import ClearSkysError, ClearSkysNoAnswer, parse

from .conftest import FULL


def test_full_answer():
    t = parse(FULL)
    assert (t.kind, t.score, t.label, t.band, t.good) == ("score", 82, "Excellent", "excellent", True)
    assert (t.best, t.cloud, t.moon, t.event, t.profile_tag) == ("19:00–06:13", 5, 29, "Geminids peak tonight", "Astro")
    assert t.made.isoformat() == "2026-12-14T21:07:00+00:00"
    assert [(n.day, n.score, n.label, n.cloud) for n in t.nights] == [
        ("Tue", 28, "Poor", 82), ("Wed", 29, "Poor", 80), ("Thu", 19, None, None)]
    # A clock change: 01:00 is skipped; an hour with no score has no band.
    assert [(h.hour, h.score, h.band) for h in t.hours] == [
        (22, 70, "good"), (23, 85, "excellent"), (0, None, None), (2, 90, "excellent")]


def test_older_server_minimal_answer():
    t = parse({"kind": "score", "score": 40, "label": "Mixed", "band": "mixed"})
    assert (t.score, t.good, t.nights, t.hours, t.event, t.made) == (40, False, [], [], None, None)


def test_unscored():
    t = parse({"kind": "unscored", "label": "No darkness tonight"})
    assert (t.kind, t.score, t.label, t.good) == ("unscored", None, "No darkness tonight", None)


@pytest.mark.parametrize("bad_hours", [
    {"h_hours": "22,23", "h_scores": "1", "h_bands": "pp"},
    {"h_hours": "22,x", "h_scores": "1,2", "h_bands": "pp"},
    {"h_hours": 5, "h_scores": "1", "h_bands": "p"},
])
def test_bad_hours_are_dropped(bad_hours):
    assert parse({"kind": "score", "score": 1, "label": "Poor", "band": "poor", **bad_hours}).hours == []


def test_errors():
    with pytest.raises(ClearSkysNoAnswer):
        parse({"kind": "none"})
    for bad in (None, [], {"kind": "weird"}):
        with pytest.raises(ClearSkysError):
            parse(bad)
