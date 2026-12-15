# ClearSkys for Home Assistant

Tonight's stargazing forecast in Home Assistant, from [ClearSkys](https://clearskys.app): a score from 0 to 100 for any place on Earth, the best viewing window, cloud, moon, the next nights, tonight hour by hour, and meteor shower peaks.

Use it to get a notification when tonight is worth going out, turn the garden lights off on clear nights, or put the night on a dashboard.

## Install

**HACS (recommended)**

1. In HACS, open the menu (⋮) → **Custom repositories**, add `https://github.com/steaura/clearskys-homeassistant` as an **Integration**.
2. Search for **ClearSkys** in HACS and download it.
3. Restart Home Assistant.

**Manually:** copy `custom_components/clearskys` into your `config/custom_components` folder and restart.

## Set up

**Settings → Devices & services → Add integration → ClearSkys.**

| Field | |
|---|---|
| Name | What the place is called in Home Assistant (default: your home's name) |
| Latitude, longitude | Default: your home. Add the integration again for a dark-sky site you drive to. |
| Scoring profile | How the night is scored, as in the ClearSkys app: General, Astrophotography, Visual / Binoculars, Planetary / Lunar, Aurora chasing. Change it later under **Configure**. |

## Entities

Each place is a device, `ClearSkys <name>`.

| Entity | State | Notes |
|---|---|---|
| `sensor.clearskys_<name>_tonight_score` | 0–100 | Attributes: `label`, `band`, `profile`, `best_window`, `hourly` (tonight hour by hour: local `hour`, `score`, `band`), `next_nights` |
| `sensor.clearskys_<name>_tonight_rating` | Poor, Mixed, Good, Excellent | Or "No darkness tonight" in summer at high latitudes |
| `binary_sensor.clearskys_<name>_good_night_tonight` | on / off | On when tonight scores Good or Excellent: the one to automate on |
| `sensor.clearskys_<name>_best_window` | e.g. `22:00–02:00` | The clearest stretch of darkness, in the place's time |
| `sensor.clearskys_<name>_cloud_tonight` | % | |
| `sensor.clearskys_<name>_moon_illumination` | % | |
| `sensor.clearskys_<name>_meteor_shower` | e.g. `Geminids peak tonight` | Unknown when no major shower is near its peak |
| `sensor.clearskys_<name>_tomorrow_night_score` | 0–100 | Attributes: `day`, `label`, `cloud`, `best_window` |
| `sensor.clearskys_<name>_sunset` | time | |
| `sensor.clearskys_<name>_forecast_updated` | time | When ClearSkys worked the forecast out (diagnostic) |

## Example automations

**Tell me at sunset when tonight is good**

```yaml
automation:
  - alias: "Clear night tonight"
    triggers:
      - trigger: sun
        event: sunset
    conditions:
      - condition: state
        entity_id: binary_sensor.clearskys_home_good_night_tonight
        state: "on"
    actions:
      - action: notify.notify
        data:
          title: "Clear skies tonight"
          message: >
            {{ states('sensor.clearskys_home_tonight_rating') }}
            ({{ states('sensor.clearskys_home_tonight_score') }}/100),
            best {{ states('sensor.clearskys_home_best_window') }}.
```

**Meteor shower reminder**

```yaml
automation:
  - alias: "Meteor shower tonight"
    triggers:
      - trigger: time
        at: "17:00:00"
    conditions:
      - condition: template
        value_template: "{{ 'tonight' in states('sensor.clearskys_home_meteor_shower') }}"
    actions:
      - action: notify.notify
        data:
          message: >
            {{ states('sensor.clearskys_home_meteor_shower') }}.
            Tonight scores {{ states('sensor.clearskys_home_tonight_score') }}/100.
```

**Dashboard: tonight hour by hour** (a Markdown card)

```yaml
type: markdown
content: >
  {% set s = 'sensor.clearskys_home_tonight_score' %}
  **{{ states('sensor.clearskys_home_tonight_rating') }} · {{ states(s) }}/100**
  {% for h in state_attr(s, 'hourly') or [] %}
  {{ '%02d' % h.hour }}:00 {{ h.score if h.score is not none else '–' }}
  {% endfor %}
```

## How it works

The integration asks ClearSkys for tonight's forecast every 30 minutes. That's as often as the forecast changes: ClearSkys works each place out from the latest weather model runs and keeps it for 30 minutes. If ClearSkys is briefly busy, the last forecast stays until the next update.

It sends only the coordinates you entered and the profile. No account is needed.

## Credits

Forecast by [ClearSkys](https://clearskys.app). Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

The full forecast, with charts, the moon, planets and meteor showers, is at [clearskys.app](https://clearskys.app), and as an Android app with a home-screen widget on [Google Play](https://play.google.com/store/apps/details?id=app.clearskys.android).

## Licence

MIT
