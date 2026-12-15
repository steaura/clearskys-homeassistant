"""Constants for the ClearSkys integration."""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "clearskys"

API_URL = "https://clearskys.app/api/tonight"
SITE_URL = "https://clearskys.app"
VERSION = "1.1.0"
USER_AGENT = f"HomeAssistant-ClearSkys/{VERSION} (+https://github.com/steaura/clearskys-homeassistant)"

# The server works each place out at most once every 30 minutes and caches it,
# so polling more often only returns the same answer.
UPDATE_INTERVAL = timedelta(minutes=30)
REQUEST_TIMEOUT = 20
# A busy server keeps the last forecast up to this long; then unavailable.
KEEP_LAST_FOR = timedelta(hours=2)

CONF_PROFILE = "profile"
DEFAULT_PROFILE = "default"
# The app's scoring profiles (clearskys.app). "default" is General.
PROFILES = ["default", "astrophotography", "visual", "planetary", "aurora"]

ATTRIBUTION = "Stargazing forecast by ClearSkys (clearskys.app). Weather data by Open-Meteo.com (CC BY 4.0)"

# Score bands, as the site and app colour them.
GOOD_BANDS = ("good", "excellent")
BAND_LETTERS = {"p": "poor", "m": "mixed", "g": "good", "e": "excellent"}
# Forecast confidence, as the site labels it.
CONFIDENCE_LEVELS = ["high", "moderate", "low"]
