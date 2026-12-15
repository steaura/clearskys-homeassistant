"""Setup, entities, the profile, and failures."""
from datetime import timedelta

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.clearskys.const import API_URL, DOMAIN

from .conftest import FULL

DATA = {CONF_NAME: "Galgorm", CONF_LATITUDE: 54.863, CONF_LONGITUDE: -6.307, "profile": "astrophotography"}


async def _setup(hass, entry):
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_entities(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    entry = MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA, unique_id="54.86,-6.31,astrophotography")
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED
    # The request: 4 decimals, the profile, our User-Agent.
    method, url, _, headers = aioclient_mock.mock_calls[0]
    assert url.query["lat"] == "54.8630" and url.query["lon"] == "-6.3070"
    assert url.query["profile"] == "astrophotography"
    assert headers["User-Agent"].startswith("HomeAssistant-ClearSkys/")
    s = hass.states.get("sensor.clearskys_galgorm_tonight_score")
    assert s.state == "82"
    assert s.attributes["profile"] == "Astro" and s.attributes["best_window"] == "19:00–06:13"
    assert s.attributes["hourly"][1] == {"hour": 23, "time": None, "score": 85,
                                              "band": "excellent"}
    assert s.attributes["next_nights"][0]["day"] == "Tue"
    assert "clearskys.app" in s.attributes["attribution"]
    assert hass.states.get("sensor.clearskys_galgorm_tonight_rating").state == "Excellent"
    assert hass.states.get("sensor.clearskys_galgorm_cloud_tonight").state == "5"
    assert hass.states.get("sensor.clearskys_galgorm_moon_illumination").state == "29"
    assert hass.states.get("sensor.clearskys_galgorm_meteor_shower").state == "Geminids peak tonight"
    assert hass.states.get("sensor.clearskys_galgorm_tomorrow_night_score").state == "28"
    assert hass.states.get("sensor.clearskys_galgorm_forecast_updated").state.startswith("2026-12-14T21:07")
    assert hass.states.get("binary_sensor.clearskys_galgorm_good_night_tonight").state == "on"


async def test_general_sends_no_profile_and_missing_extras_are_unknown(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json={"kind": "score", "score": 30, "label": "Poor", "band": "poor"})
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data={**DATA, "profile": "default"}))
    assert "profile" not in aioclient_mock.mock_calls[0][1].query
    assert hass.states.get("sensor.clearskys_galgorm_meteor_shower").state == "unknown"
    assert hass.states.get("sensor.clearskys_galgorm_tomorrow_night_score").state == "unknown"
    assert hass.states.get("binary_sensor.clearskys_galgorm_good_night_tonight").state == "off"
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").attributes["profile"] == "General"


async def test_busy_server_keeps_last_forecast(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json={"kind": "none"})
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 1
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "82"


async def test_busy_server_keeps_last_forecast_two_hours_only(hass: HomeAssistant, aioclient_mock, freezer):
    aioclient_mock.get(API_URL, json=FULL)
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json={"kind": "none"})

    async def poll():
        freezer.tick(timedelta(minutes=31))
        async_fire_time_changed(hass)
        await hass.async_block_till_done()

    for _ in range(3):   # 93 minutes
        await poll()
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "82"
    await poll()         # 124 minutes
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "unavailable"
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, json=FULL)
    await poll()
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "82"


async def test_confidence_sensor(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    s = hass.states.get("sensor.clearskys_galgorm_forecast_confidence")
    assert s.state == "high" and s.attributes["method"] == "stability"
    assert s.attributes["options"] == ["high", "moderate", "low"]


async def test_older_server_has_no_confidence(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json={k: v for k, v in FULL.items() if not k.startswith("conf")})
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    assert hass.states.get("sensor.clearskys_galgorm_forecast_confidence").state == "unknown"


async def test_hourly_attribute_has_times(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json={**FULL, "h_start": 1797285600})
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    hourly = hass.states.get("sensor.clearskys_galgorm_tonight_score").attributes["hourly"]
    assert hourly[0] == {"hour": 22, "time": "2026-12-14T22:00:00+00:00", "score": 70, "band": "good"}
    assert hourly[2] == {"hour": 0, "time": "2026-12-15T00:00:00+00:00", "score": None, "band": None}


async def test_server_error_makes_entities_unavailable(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    aioclient_mock.clear_requests()
    aioclient_mock.get(API_URL, status=502)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=31))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "unavailable"


async def test_first_fetch_failing_retries_setup(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, status=500)
    entry = MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA)
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_unscored_night(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json={"kind": "unscored", "label": "No darkness tonight"})
    await _setup(hass, MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA))
    assert hass.states.get("sensor.clearskys_galgorm_tonight_score").state == "unknown"
    assert hass.states.get("sensor.clearskys_galgorm_tonight_rating").state == "No darkness tonight"
    assert hass.states.get("binary_sensor.clearskys_galgorm_good_night_tonight").state == "unknown"


async def test_unload(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    entry = MockConfigEntry(domain=DOMAIN, title="Galgorm", data=DATA)
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
