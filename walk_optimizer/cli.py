import argparse
import sys
from .weather import get_best_walk_times


FACTOR_LABELS = {
    "sun": "Sunshine",
    "radiation": "Radiation",
    "clouds": "Cloud cover",
    "temp": "Temperature",
    "wind": "Wind",
    "rain": "Rain risk",
    "uv": "UV index",
    "humidity": "Humidity",
    "visibility": "Visibility",
}

FACTOR_RAW_FMT = {
    "sun": lambda r: f"{r['sunshine_min']} min of sunshine",
    "radiation": lambda r: f"{r['radiation']} W/m\u00b2 direct",
    "clouds": lambda r: f"{r['cloud_eff']}% effective cloud",
    "temp": lambda r: f"{r['temp']}\u00b0F feels-like",
    "wind": lambda r: f"{r['wind']} mph",
    "rain": lambda r: f"{r['precip_prob']}%",
    "uv": lambda r: f"{r['uv']}",
    "humidity": lambda r: f"{r['humidity']}%",
    "visibility": lambda r: f"{r['visibility_km']} km",
}

FACTOR_DIFF_LABELS = {
    "sun": "sunshine duration",
    "radiation": "solar radiation",
    "clouds": "cloud cover",
    "temp": "temperature comfort",
    "wind": "wind conditions",
    "rain": "rain risk",
    "uv": "UV conditions",
    "humidity": "humidity",
    "visibility": "visibility",
}


def render_compact(rank, res):
    raw = res["raw"]
    header = f"#{rank}  {res['time']}  |  Score: {res['score']}  |  {res['conditions']}"
    print(header)

    # Show non-zero breakdown factors sorted by value descending
    parts = []
    for key, val in sorted(res["breakdown"].items(), key=lambda x: x[1], reverse=True):
        if val != 0:
            label = FACTOR_LABELS.get(key, key)
            sign = "+" if val >= 0 else ""
            parts.append(f"{label} {sign}{val}")
    if parts:
        print(f"    {' \u00b7 '.join(parts)}")
    print()


def render_verbose(rank, res):
    print("=" * 40)
    print(f" #{rank}  {res['time']}")
    print("=" * 40)
    print(f" Score: {res['score']}  |  {res['conditions']}")
    print()
    print(" Breakdown:")

    raw = res["raw"]
    for key in ["sun", "radiation", "clouds", "temp", "wind", "uv", "rain", "visibility", "humidity"]:
        val = res["breakdown"].get(key, 0)
        label = FACTOR_LABELS.get(key, key)
        sign = "+" if val >= 0 else ""
        raw_str = FACTOR_RAW_FMT.get(key, lambda r: "")(raw)
        # Align with dots
        dots = "." * (16 - len(label))
        print(f"   {label} {dots} {sign}{val:<4} ({raw_str})")
    print()


def explain_difference(r1, r2):
    diff = {}
    for key in r1["breakdown"]:
        d = r1["breakdown"][key] - r2["breakdown"].get(key, 0)
        if d != 0:
            diff[key] = d

    # Only show factors where #1 actually scored better
    advantages = {k: v for k, v in diff.items() if v > 0}
    top = sorted(advantages.items(), key=lambda x: x[1], reverse=True)[:2]
    parts = []
    for key, delta in top:
        label = FACTOR_DIFF_LABELS.get(key, key)
        parts.append(f"better {label}")

    if parts:
        return "Why #1 over #2: " + ", ".join(parts)
    return ""


def main():
    parser = argparse.ArgumentParser(description="Find optimal walk times based on weather data.")
    parser.add_argument("--zip", type=str, required=True, help="US Zip Code.")
    parser.add_argument("--days", type=int, default=1, help="Number of days to forecast (1 for today).")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed score breakdown.")
    args = parser.parse_args()

    try:
        results = get_best_walk_times(args.zip, args.days)

        if not results:
            print(f"No good walk times found in the next {args.days} day(s). "
                  "The forecast may have unfavorable conditions (cold, rain, high wind).")
            return

        multi_day = args.days > 1

        for i, res in enumerate(results, 1):
            if args.verbose:
                render_verbose(i, res)
            else:
                render_compact(i, res)

        if not multi_day and len(results) >= 2:
            explanation = explain_difference(results[0], results[1])
            if explanation:
                print(explanation)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
