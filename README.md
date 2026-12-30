# ClearSkys for Home Assistant

Tonight's stargazing forecast in Home Assistant, from [ClearSkys](https://clearskys.app): a score from 0 to 100 for any place on Earth, the best viewing window, cloud, moon, the next nights, tonight hour by hour, and meteor shower peaks.

Use it to get a notification when tonight is worth going out, turn the garden lights off on clear nights, or put the night on a dashboard.

## Install

**HACS (recommended)**

1. In HACS, search for **ClearSkys** and download it, or [open it in your HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=steaura&repository=clearskys-homeassistant&category=integration).
2. Restart Home Assistant.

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

**Your entity IDs may differ from the ones below.** Home Assistant builds them from the device's name and can add the area, so yours could be `sensor.home_clearskys_home_tonight_score`. Find yours in **Developer tools → States** (search for `clearskys`) and use those in the examples.

| Entity | State | Notes |
|---|---|---|
| `sensor.clearskys_<name>_tonight_score` | 0–100 | Attributes: `label`, `band`, `profile`, `best_window`, `hourly` (tonight hour by hour: local `hour`, `time` it starts, `score`, `band`), `next_nights` |
| `sensor.clearskys_<name>_tonight_rating` | Poor, Mixed, Good, Excellent | Or "No darkness tonight" in summer at high latitudes |
| `binary_sensor.clearskys_<name>_good_night_tonight` | on / off | On when tonight scores Good or Excellent: the one to automate on |
| `sensor.clearskys_<name>_best_window` | e.g. `22:00–02:00` | The clearest stretch of darkness, in the place's time |
| `sensor.clearskys_<name>_cloud_tonight` | % | |
| `sensor.clearskys_<name>_moon_illumination` | % | |
| `sensor.clearskys_<name>_forecast_confidence` | High, Moderate, Low | How far to trust tonight's score. Attribute `method`: `stability` (how steady ClearSkys's forecast for this place has been over recent updates) or `horizon` (too little history yet, so judged on lead time alone: Moderate at best). A place gains history as ClearSkys forecasts it, so a new one reads Moderate at first. Needs ClearSkys's server from 15 Dec 2026 |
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
      - condition: not
        conditions:
          - condition: state
            entity_id: sensor.clearskys_home_forecast_confidence
            state: "low"
    actions:
      - action: notify.notify
        data:
          title: "Clear skies tonight"
          message: >
            {{ states('sensor.clearskys_home_tonight_rating') }}
            ({{ states('sensor.clearskys_home_tonight_score') }}/100),
            best {{ states('sensor.clearskys_home_best_window') }},
            {{ states('sensor.clearskys_home_forecast_confidence') | capitalize }} confidence.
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

## Example dashboard cards

Each card names its sensors once at the top: change `sensor.clearskys_home_` to your own prefix (see **Entities**).

**Tonight hour by hour as coloured dots** (the built-in Markdown card)

```yaml
type: markdown
content: |
  {% set p = 'sensor.clearskys_home_' %}
  {% set s = p ~ 'tonight_score' %}
  {% set dot = {'excellent': '🟢', 'good': '🟢', 'mixed': '🟡', 'poor': '🔴'} %}
  {% set hrs = state_attr(s, 'hourly') or [] %}
  ### {{ states(s) }}/100 · {{ states(p ~ 'tonight_rating') }}
  {% if states(p ~ 'best_window') not in ['unknown', 'unavailable'] %}Best {{ states(p ~ 'best_window') }}{% else %}No clear window tonight{% endif %}

  |{% for h in hrs %} {{ '%02d' % h.hour }} |{% endfor %}
  |{% for h in hrs %}:-:|{% endfor %}
  |{% for h in hrs %} {{ dot.get(h.band, '⚪') }} |{% endfor %}
```

Use `content: |`, not `content: >`: `>` joins the lines and breaks the table.

**Tonight hour by hour as bars** (needs [ApexCharts Card](https://github.com/RomRider/apexcharts-card), from HACS)

```yaml
type: custom:apexcharts-card
header:
  show: true
  title: Tonight
  show_states: true
graph_span: 24h
span:
  start: hour
  offset: -2h
now:
  show: true
  label: Now
yaxis:
  - min: 0
    max: 100
    decimals: 0
apex_config:
  legend:
    show: false
  plotOptions:
    bar:
      columnWidth: 80%
      colors:
        ranges:
          - { from: 0, to: 44.9, color: "#f07070" }      # Poor
          - { from: 45, to: 64.9, color: "#f0c04e" }     # Mixed
          - { from: 65, to: 79.9, color: "#b5de6a" }     # Good
          - { from: 80, to: 100, color: "#46e0a2" }      # Excellent
series:
  - entity: sensor.clearskys_home_tonight_score
    name: Score
    type: column
    show:
      in_header: raw
    data_generator: |
      return (entity.attributes.hourly || [])
        .filter((h) => h.time && h.score !== null)
        .map((h) => [new Date(h.time).getTime(), h.score]);
```

The chart runs from two hours ago to a day ahead, so the whole night fits whenever you look. Bars need version 1.0.2 or later (each hour's `time`).

## How it works

The integration asks ClearSkys for tonight's forecast every 30 minutes. That's as often as the forecast changes: ClearSkys works each place out from the latest weather model runs and keeps it for 30 minutes. If ClearSkys is briefly busy, the last forecast stays, for up to two hours; after that the entities go unavailable until a new forecast arrives, so nothing automates on an old one.

It sends only the coordinates you entered and the profile. No account is needed.

## Credits

Forecast by [ClearSkys](https://clearskys.app). Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0).

The full forecast, with charts, the moon, planets and meteor showers, is at [clearskys.app](https://clearskys.app), and as an Android app with a home-screen widget on [Google Play](https://play.google.com/store/apps/details?id=app.clearskys.android).

## Licence

MIT
