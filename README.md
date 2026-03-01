# traase-of-light

A lightweight CLI that tells you the best time to go for a walk to maximize sunlight exposure — powered by real-time weather data.

## What it does

`sun_walk` takes a US zip code, fetches hourly weather forecasts from the [Open-Meteo API](https://open-meteo.com/), and ranks the top 3 hours for an outdoor walk based on:

- **Sunshine duration** — minutes of actual sunshine per hour (primary signal)
- **Solar radiation** — direct beam strength (W/m²)
- **Cloud cover** — weighted by layer (low clouds block sun far more than high cirrus)
- **UV index** — rewards ideal vitamin D range (UV 3–6), penalizes extremes
- **Feels-like temperature** — comfort scoring with ideal/good/cold/hot tiers
- **Wind, precipitation risk, visibility, and humidity**

Every result includes a **score breakdown** so you can see exactly why one hour ranks above another.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Best walk times for today
sun_walk --zip 01108

# Include tomorrow and the next day
sun_walk --zip 01108 --days 3

# Full detailed breakdown per factor
sun_walk --zip 01108 --verbose
```

### Options

| Flag        | Required | Default | Description                                |
|-------------|----------|---------|--------------------------------------------|
| `--zip`     | Yes      | —       | US zip code to check weather for           |
| `--days`    | No       | `1`     | Number of days to forecast (1 = today only)|
| `--verbose` | No       | off     | Show full per-factor breakdown table       |

### Example Output (default)

```
#1  Today at 3:00 PM  |  Score: 41  |  72°F, clear skies, and strong direct sunlight (715 W/m²).
    Sunshine +18 · Temperature +10 · Radiation +8 · Cloud cover +5 · Wind +3 · UV index +3 · Visibility +2

#2  Today at 2:00 PM  |  Score: 35  |  68°F and moderate direct sunlight (490 W/m²).
    Sunshine +12 · Temperature +10 · Radiation +4 · Cloud cover +3 · Wind +3 · UV index +3

#3  Tomorrow at 1:00 PM  |  Score: 29  |  55°F, clear skies, and moderate direct sunlight (320 W/m²).
    Sunshine +18 · Cloud cover +5 · Radiation +4 · UV index +3 · Wind +3 · Temperature +1

Why #1 over #2: more sunshine duration, more cloud cover
```

### Example Output (--verbose)

```
════════════════════════════════════════
 #1  Today at 3:00 PM
════════════════════════════════════════
 Score: 41  |  72°F, clear skies, and strong direct sunlight (715 W/m²).

 Breakdown:
   Sunshine ........ +18  (52 min of sunshine)
   Temperature ..... +10  (72°F feels-like)
   Radiation ....... +8   (715 W/m² direct)
   Cloud cover ..... +5   (12% effective cloud)
   Wind ............ +3   (6.0 mph)
   UV index ........ +3   (4.2)
   Visibility ...... +2   (25.0 km)
   Rain risk ....... +0   (5%)
   Humidity ........ +0   (45%)
```

If no suitable walk times are found:

```
No good walk times found in the next 1 day(s). The forecast may have unfavorable conditions (cold, rain, high wind).
```

## Scoring Logic

### Hard Exclusions (hour is skipped entirely)

- Precipitation probability > 50% or actual precipitation > 1.0 mm
- Feels-like temperature below 15°F or above 100°F
- Wind speed > 25 mph or gusts > 40 mph
- Nighttime hours

### Soft Scoring

| Factor                        | Condition              | Points |
|-------------------------------|------------------------|--------|
| **Sunshine duration**         | >= 50 min              | +18    |
|                               | 30–49 min              | +12    |
|                               | 15–29 min              | +6     |
| **Solar radiation** (DNI)     | > 600 W/m²             | +8     |
|                               | 300–600 W/m²           | +4     |
| **Cloud cover** (weighted)    | < 20% effective        | +5     |
|                               | 20–39%                 | +3     |
|                               | 40–59%                 | +1     |
|                               | >= 60%                 | -2     |
| **Temperature**               | 60–75°F (ideal)        | +10    |
|                               | 50–59 / 76–82°F        | +5     |
|                               | 32–49°F                | +1     |
|                               | < 32°F                 | -3     |
|                               | > 82°F                 | -2     |
| **Wind**                      | < 10 mph               | +3     |
|                               | > 20 mph               | -3     |
| **UV index**                  | 3–6 (ideal vitamin D)  | +3     |
|                               | < 3 (weak sun)         | -1     |
|                               | > 8 (harsh)            | -5     |
| **Visibility**                | >= 20 km               | +2     |
|                               | < 5 km (fog/haze)      | -3     |
| **Rain risk**                 | > 30% probability      | -5     |
|                               | 10–30%                 | -2     |
| **Humidity + heat**           | > 75% humid AND > 75°F | -3     |

Cloud cover is weighted by layer: `low × 1.0 + mid × 0.5 + high × 0.15` — because low clouds block sunlight far more than high cirrus.

## Data Source

All weather data is provided by [Open-Meteo](https://open-meteo.com/) — free, open-source, no API key required.

## License

MIT
