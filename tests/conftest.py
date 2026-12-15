"""Fixtures: Home Assistant with custom integrations enabled, and API answers."""
import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

FULL = {
    "kind": "score", "score": 82, "label": "Excellent", "band": "excellent", "at": 1797282420,
    "sunset": 1797267480, "best": "19:00–06:13", "cloud": 5, "moon": 29,
    "n1_day": "Tue", "n1_score": 28, "n1_band": "poor", "n1_label": "Poor", "n1_cloud": 82,
    "n2_day": "Wed", "n2_score": 29, "n2_band": "poor", "n2_label": "Poor", "n2_cloud": 80,
    "n3_day": "Thu", "n3_score": 19, "n3_band": "poor",
    "h_hours": "22,23,0,2", "h_scores": "70,85,,90", "h_bands": "ge-e",
    "event": "Geminids peak tonight", "profile_tag": "Astro",
    "conf": "High", "conf_method": "stability",
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield
