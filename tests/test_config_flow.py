"""The setup form and the options form."""
from homeassistant import config_entries
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.clearskys.const import API_URL, DOMAIN

from .conftest import FULL

INPUT = {CONF_NAME: "Kielder", CONF_LATITUDE: 55.23, CONF_LONGITUDE: -2.58, "profile": "visual"}


async def _start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def test_form_defaults_to_home_and_creates(hass: HomeAssistant, aioclient_mock):
    hass.config.latitude, hass.config.longitude = 54.86, -6.28
    aioclient_mock.get(API_URL, json=FULL)
    r = await _start(hass)
    assert r["type"] is FlowResultType.FORM and r["errors"] == {}
    defaults = {str(k): k.default() for k in r["data_schema"].schema}
    assert defaults[CONF_LATITUDE] == 54.86 and defaults["profile"] == "default"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], INPUT)
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["title"] == "Kielder" and r["data"] == INPUT
    assert r["result"].unique_id == "55.2300,-2.5800,visual"


async def test_cannot_connect(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, status=500)
    r = await _start(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], INPUT)
    assert r["type"] is FlowResultType.FORM and r["errors"] == {"base": "cannot_connect"}


async def test_busy_server_still_creates(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json={"kind": "none"})
    r = await _start(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], INPUT)
    assert r["type"] is FlowResultType.CREATE_ENTRY


async def test_same_place_and_profile_once(hass: HomeAssistant, aioclient_mock):
    MockConfigEntry(domain=DOMAIN, data=INPUT, unique_id="55.23,-2.58,visual").add_to_hass(hass)
    r = await _start(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], INPUT)
    assert r["type"] is FlowResultType.ABORT and r["reason"] == "already_configured"


async def test_nearby_place_is_its_own(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    MockConfigEntry(domain=DOMAIN, data=INPUT, unique_id="55.2300,-2.5800,visual").add_to_hass(hass)
    r = await _start(hass)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {**INPUT, CONF_LATITUDE: 55.234})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["result"].unique_id == "55.2340,-2.5800,visual"


async def test_options_change_profile(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(API_URL, json=FULL)
    entry = MockConfigEntry(domain=DOMAIN, data=INPUT)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] is FlowResultType.FORM
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"profile": "aurora"})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data.profile == "aurora"
    assert aioclient_mock.mock_calls[-1][1].query["profile"] == "aurora"
