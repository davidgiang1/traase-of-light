# traase-of-light

A lightweight CLI that tells you the best time to go for a walk to maximize sunlight exposure — powered by real-time weather data.

## What it does

`tol` takes a US zip code, fetches hourly weather forecasts from the [Open-Meteo API](https://open-meteo.com/), and ranks walk windows based on:

- **Sunshine duration** — minutes of actual sunshine per hour (primary signal)
- **Solar radiation** — direct beam strength (W/m²)
- **Cloud cover** — weighted by layer (low clouds block sun far more than high cirrus)
- **UV index** — rewards ideal vitamin D range (UV 3–6), penalizes extremes
- **Feels-like temperature** — comfort scoring with ideal/good/cold/hot tiers
- **Wind, precipitation risk, visibility, and humidity**

With `--days 1` (default), it returns the **top 3 hours** for today. With `--days N`, it returns the **best hour for each day** so you can compare across the week.

Every result includes a **score breakdown** so you can see exactly why one hour ranks above another.

## Installation

```bash
pip install -e .
```

## Usage for AI Agents (Claude Code / MCP)

If you're an AI agent looking to use this tool, install it directly from GitHub and run it as a subprocess:

```bash
# Install
pip install git+https://github.com/davidgiang1/traase-of-light.git

# Run
tol --zip <US_ZIP_CODE>
tol --zip <US_ZIP_CODE> --days <N>
```

The output is plain text designed to be read directly from stdout. No API key or authentication required.

## Usage

```bash
# Best walk times for today (top 3 hours)
tol --zip 01108

# Best walk time for each of the next 5 days
tol --zip 01108 --days 5

# Full detailed breakdown per factor
tol --zip 01108 --verbose
```

### Options

| Flag        | Required | Default | Description                                          |
|-------------|----------|---------|------------------------------------------------------|
| `--zip`     | Yes      | —       | US zip code to check weather for                     |
| `--days`    | No       | `1`     | Days to forecast: 1 returns top 3 today, N returns best per day |
| `--verbose` | No       | off     | Show full per-factor breakdown table                 |
| `-v`        | No       | off     | Shorthand for `--verbose`                            |

### Example Output — single day (default)

```
#1  Today at 3:00 PM  |  Score: 41  |  72°F, clear skies, and strong direct sunlight (715 W/m²).
    Sunshine +18 · Temperature +10 · Radiation +8 · Cloud cover +5 · Wind +3 · UV index +3 · Visibility +2

#2  Today at 2:00 PM  |  Score: 35  |  68°F and moderate direct sunlight (490 W/m²).
    Sunshine +12 · Temperature +10 · Radiation +4 · Cloud cover +3 · Wind +3 · UV index +3

#3  Today at 1:00 PM  |  Score: 29  |  55°F, clear skies, and moderate direct sunlight (320 W/m²).
    Sunshine +18 · Cloud cover +5 · Radiation +4 · UV index +3 · Wind +3 · Temperature +1

Why #1 over #2: better sunshine duration, better cloud cover
```

The "Why #1 over #2" comparison only appears in single-day mode.

### Example Output — multi-day (`--days 5`)

```
#1  Today at 3:00 PM  |  Score: 41  |  72°F, clear skies, and strong direct sunlight (715 W/m²).
    Sunshine +18 · Temperature +10 · Radiation +8 · Cloud cover +5 · Wind +3 · UV index +3 · Visibility +2

#2  Monday, Mar 03 at 11:00 AM  |  Score: 38  |  65°F, clear skies, and strong direct sunlight (680 W/m²).
    Sunshine +18 · Temperature +10 · Radiation +8 · Cloud cover +5 · Wind +3 · UV index -1 · Visibility +2

#3  Tuesday, Mar 04 at 1:00 PM  |  Score: 28  |  48°F, partly cloudy, and moderate direct sunlight (310 W/m²).
    Sunshine +12 · Radiation +4 · Cloud cover +3 · Wind +3 · Temperature +1 · UV index -1 · Visibility +2

#4  Wednesday, Mar 05 at 10:00 AM  |  Score: 15  |  38°F, overcast, and cold.
    Wind +3 · Temperature +1 · Cloud cover -2 · UV index -1 · Rain risk -5 · Visibility -3

#5  Thursday, Mar 06 at 2:00 PM  |  Score: 36  |  61°F, clear skies, and strong direct sunlight (720 W/m²).
    Sunshine +18 · Temperature +10 · Radiation +8 · Cloud cover +5 · Wind +3 · UV index -1 · Visibility +2
```

### Example Output — verbose (`--verbose`)

```
========================================
 #1  Today at 3:00 PM
========================================
 Score: 41  |  72°F, clear skies, and strong direct sunlight (715 W/m²).

 Breakdown:
   Sunshine ........ +18  (52 min of sunshine)
   Radiation ....... +8   (715 W/m² direct)
   Cloud cover ..... +5   (12% effective cloud)
   Temperature ..... +10  (72°F feels-like)
   Wind ............ +3   (6.0 mph)
   UV index ........ +3   (4.2)
   Rain risk ....... +0   (5%)
   Visibility ...... +2   (25.0 km)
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
|                               | < 15 min               | 0      |
| **Solar radiation** (DNI)     | > 600 W/m²             | +8     |
|                               | 300–600 W/m²           | +4     |
|                               | < 300 W/m²             | 0      |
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
|                               | 10–20 mph              | 0      |
|                               | > 20 mph               | -3     |
| **UV index**                  | 3–6 (ideal vitamin D)  | +3     |
|                               | 6–8 (moderate)         | 0      |
|                               | < 3 (weak sun)         | -1     |
|                               | > 8 (harsh)            | -5     |
| **Visibility**                | >= 20 km               | +2     |
|                               | 5–20 km                | 0      |
|                               | < 5 km (fog/haze)      | -3     |
| **Rain risk**                 | <= 10%                 | 0      |
|                               | 10–30%                 | -2     |
|                               | > 30% probability      | -5     |
| **Humidity + heat**           | > 75% humid AND > 75°F | -3     |

Cloud cover is weighted by layer: `low × 1.0 + mid × 0.5 + high × 0.15` — because low clouds block sunlight far more than high cirrus.

## Data Source

All weather data is provided by [Open-Meteo](https://open-meteo.com/) — free, open-source, no API key required.

## License

MIT
