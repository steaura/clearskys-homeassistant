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


def test_hour_start_times():
    t = parse({**FULL, "h_start": 1797285600})   # 2026-12-14T22:00Z
    assert [h.start.isoformat() for h in t.hours] == [
        "2026-12-14T22:00:00+00:00", "2026-12-14T23:00:00+00:00",
        "2026-12-15T00:00:00+00:00", "2026-12-15T01:00:00+00:00"]
    assert all(h.start is None for h in parse(FULL).hours)   # older server


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1, 101, 1e300, "82", True, None])
def test_out_of_range_numbers_are_unknown(bad):
    t = parse({**FULL, "score": bad, "cloud": bad, "moon": bad, "n1_score": bad})
    assert (t.score, t.cloud, t.moon) == (None, None, None)
    assert [n.day for n in t.nights] == ["Wed", "Thu"]   # a night with no usable score is left out


@pytest.mark.parametrize("bad", [float("nan"), -5, 10**15, "x"])
def test_bad_times_are_unknown(bad):
    t = parse({**FULL, "at": bad, "sunset": bad, "h_start": bad})
    assert (t.made, t.sunset, t.hours[0].start) == (None, None, None)


@pytest.mark.parametrize("bad_hours", [
    {"h_hours": "22,24", "h_scores": "1,2", "h_bands": "pp"},
    {"h_hours": "22,23", "h_scores": "1,120", "h_bands": "pe"},
    {"h_hours": "22,23", "h_scores": "1,2", "h_bands": "px"},
])
def test_hours_out_of_range_drop_the_strip(bad_hours):
    assert parse({"kind": "score", "score": 1, "label": "Poor", "band": "poor", **bad_hours}).hours == []


@pytest.mark.parametrize(("conf", "method", "want"), [
    ("High", "stability", ("high", "stability")), ("Moderate", "horizon", ("moderate", "horizon")),
    ("Low", "stability", ("low", "stability")), ("Very sure", "x", (None, None)), (None, "x", (None, None)),
    (3, "x", (None, None)),
])
def test_confidence(conf, method, want):
    t = parse({**FULL, "conf": conf, "conf_method": method})
    assert (t.confidence, t.confidence_method) == want


def test_errors():
    with pytest.raises(ClearSkysNoAnswer):
        parse({"kind": "none"})
    for bad in (None, [], {"kind": "weird"}):
        with pytest.raises(ClearSkysError):
            parse(bad)
