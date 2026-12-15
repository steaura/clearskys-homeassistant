"""The ClearSkys tonight API: one request, parsed into plain Python."""
from __future__ import annotations

import asyncio
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import aiohttp

from .const import API_URL, BAND_LETTERS, CONFIDENCE_LEVELS, DEFAULT_PROFILE, REQUEST_TIMEOUT, USER_AGENT


class ClearSkysError(Exception):
    """The forecast could not be fetched or read."""


class ClearSkysNoAnswer(ClearSkysError):
    """The server had no forecast for now (busy or failed); try later."""


@dataclass
class Night:
    """One of the next nights after tonight."""

    day: str
    score: int
    band: str
    label: str | None = None
    cloud: int | None = None
    best: str | None = None


@dataclass
class Hour:
    """One hour of tonight."""

    hour: int
    score: int | None
    band: str | None
    start: datetime | None = None   # when the hour starts (server v3.256.1 on)


@dataclass
class Tonight:
    """Tonight's forecast for one place."""

    kind: str                      # "score" or "unscored"
    score: int | None
    label: str
    band: str | None
    made: datetime | None = None
    sunset: datetime | None = None
    best: str | None = None
    cloud: int | None = None
    moon: int | None = None
    event: str | None = None
    profile_tag: str | None = None
    confidence: str | None = None          # "high", "moderate", "low" (server v3.257.0 on)
    confidence_method: str | None = None   # "stability" or "horizon"
    nights: list[Night] = field(default_factory=list)
    hours: list[Hour] = field(default_factory=list)

    @property
    def good(self) -> bool | None:
        if self.kind != "score" or self.band is None:
            return None
        return self.band in ("good", "excellent")


def _int(v: Any) -> int | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    if isinstance(v, float) and not math.isfinite(v):
        return None
    return round(v)


def _pct(v: Any) -> int | None:
    """A score or a percentage: 0 to 100, anything else unknown."""
    n = _int(v)
    return n if n is not None and 0 <= n <= 100 else None


def _str(v: Any) -> str | None:
    return v.strip() if isinstance(v, str) and v.strip() else None


def _time(v: Any) -> datetime | None:
    n = _int(v)
    if n is None or n <= 0:
        return None
    try:
        t = datetime.fromtimestamp(n, UTC)
    except (OverflowError, OSError, ValueError):
        return None
    # Before 2020 or past 2100 is not a forecast time.
    return t if 2020 <= t.year < 2100 else None


def _confidence(v: Any) -> str | None:
    s = _str(v)
    return s.lower() if s and s.lower() in CONFIDENCE_LEVELS else None


def _hours(data: dict) -> list[Hour]:
    hours, scores, bands = data.get("h_hours"), data.get("h_scores"), data.get("h_bands")
    if not (isinstance(hours, str) and isinstance(scores, str) and isinstance(bands, str)):
        return []
    hs, ss = hours.split(","), scores.split(",")
    if not (len(hs) == len(ss) == len(bands)):
        return []
    first = _time(data.get("h_start"))
    out = []
    for i, (h, s, b) in enumerate(zip(hs, ss, bands, strict=True)):
        try:
            hour = int(h)
            score = int(s) if s.strip() else None
        except ValueError:
            return []
        if not 0 <= hour <= 23 or (score is not None and not 0 <= score <= 100) or b not in BAND_LETTERS and b != "-":
            return []   # not the strip this integration knows: none rather than a wrong one
        out.append(Hour(hour=hour, score=score, band=BAND_LETTERS.get(b),
                        start=first + timedelta(hours=i) if first else None))
    return out


def parse(data: Any) -> Tonight:
    """The answer as a Tonight. Raises ClearSkysNoAnswer for {"kind": "none"}."""
    if not isinstance(data, dict):
        raise ClearSkysError("unexpected answer")
    kind = data.get("kind")
    if kind == "none":
        raise ClearSkysNoAnswer("no forecast available right now")
    if kind == "unscored":
        return Tonight(kind="unscored", score=None, label=_str(data.get("label")) or "No forecast",
                       band=None, profile_tag=_str(data.get("profile_tag")))
    if kind != "score":
        raise ClearSkysError(f"unexpected kind {kind!r}")
    nights = []
    for n in (1, 2, 3):
        day, score = _str(data.get(f"n{n}_day")), _pct(data.get(f"n{n}_score"))
        if day and score is not None:
            nights.append(Night(day=day, score=score, band=_str(data.get(f"n{n}_band")) or "",
                                label=_str(data.get(f"n{n}_label")), cloud=_pct(data.get(f"n{n}_cloud")),
                                best=_str(data.get(f"n{n}_best"))))
    return Tonight(
        kind="score",
        score=_pct(data.get("score")),
        label=_str(data.get("label")) or "",
        band=_str(data.get("band")),
        made=_time(data.get("at")),
        sunset=_time(data.get("sunset")),
        best=_str(data.get("best")),
        cloud=_pct(data.get("cloud")),
        moon=_pct(data.get("moon")),
        event=_str(data.get("event")),
        profile_tag=_str(data.get("profile_tag")),
        confidence=_confidence(data.get("conf")),
        confidence_method=_str(data.get("conf_method")) if _confidence(data.get("conf")) else None,
        nights=nights,
        hours=_hours(data),
    )


async def fetch(session: aiohttp.ClientSession, lat: float, lon: float,
                profile: str = DEFAULT_PROFILE) -> Tonight:
    """Tonight for a place. Raises ClearSkysError."""
    params = {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}
    if profile and profile != DEFAULT_PROFILE:
        params["profile"] = profile
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(API_URL, params=params, headers={"User-Agent": USER_AGENT,
                                                                    "Accept": "application/json"}) as r:
                if r.status != 200:
                    raise ClearSkysError(f"HTTP {r.status}")
                data = await r.json(content_type=None)
    except ClearSkysError:
        raise
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise ClearSkysError(str(err) or type(err).__name__) from err
    return parse(data)
