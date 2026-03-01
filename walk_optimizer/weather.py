import pgeocode
import requests
from datetime import datetime
import zoneinfo


def get_best_walk_times(zip_code: str, days: int = 1):
    # Geocoding
    nomi = pgeocode.Nominatim('us')
    location = nomi.query_postal_code(zip_code)

    if str(location.latitude) == 'nan' or str(location.longitude) == 'nan':
        raise ValueError(f"Invalid US zip code: {zip_code}")

    lat = location.latitude
    lon = location.longitude

    # Open-Meteo API URL
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join([
            "apparent_temperature", "precipitation_probability", "precipitation",
            "wind_speed_10m", "wind_gusts_10m", "uv_index", "is_day",
            "cloud_cover", "cloud_cover_low", "cloud_cover_mid", "cloud_cover_high",
            "relative_humidity_2m", "direct_radiation", "diffuse_radiation",
            "direct_normal_irradiance", "sunshine_duration", "visibility",
        ]),
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "mm",
        "timezone": "auto",
        "forecast_days": days
    }

    response = requests.get(url, params=params)
    response.raise_for_status()
    data = response.json()

    api_tz_str = data.get("timezone", "UTC")
    try:
        api_tz = zoneinfo.ZoneInfo(api_tz_str)
    except zoneinfo.ZoneInfoNotFoundError:
        api_tz = zoneinfo.ZoneInfo("UTC")

    now_local = datetime.now(api_tz).replace(tzinfo=None)

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    scored_hours = []

    for i in range(len(times)):
        time_str = times[i]
        dt = datetime.fromisoformat(time_str)

        # Skip past hours (keep current hour — it still has time left)
        if dt < now_local.replace(minute=0, second=0, microsecond=0):
            continue

        # Core metrics
        precip_prob = hourly["precipitation_probability"][i]
        precip = hourly["precipitation"][i]
        app_temp = hourly["apparent_temperature"][i]
        wind_speed = hourly["wind_speed_10m"][i]
        wind_gusts = hourly["wind_gusts_10m"][i]
        is_day = hourly["is_day"][i]

        # Solar & atmospheric metrics
        direct_rad = hourly["direct_radiation"][i]
        diffuse_rad = hourly["diffuse_radiation"][i]
        dni = hourly["direct_normal_irradiance"][i]
        cloud_cover = hourly["cloud_cover"][i]
        cloud_low = hourly["cloud_cover_low"][i]
        cloud_mid = hourly["cloud_cover_mid"][i]
        cloud_high = hourly["cloud_cover_high"][i]
        uv_index = hourly["uv_index"][i]
        rel_humid = hourly["relative_humidity_2m"][i]
        sunshine_dur = hourly.get("sunshine_duration", [None] * len(times))[i]
        visibility = hourly.get("visibility", [None] * len(times))[i]

        # Hard exclusions
        if precip_prob > 50 or precip > 1.0:
            continue
        if app_temp < 15 or app_temp > 100:
            continue
        if wind_speed > 25 or wind_gusts > 40:
            continue
        if is_day == 0:
            continue

        # --- Scoring with breakdown dict ---
        breakdown = {}
        conditions_parts = [f"{int(round(app_temp))}\u00b0F"]

        # Sunshine duration (primary sunlight signal)
        sunshine_min = (sunshine_dur or 0) / 60
        if sunshine_min >= 50:
            breakdown["sun"] = 18
        elif sunshine_min >= 30:
            breakdown["sun"] = 12
        elif sunshine_min >= 15:
            breakdown["sun"] = 6
        else:
            breakdown["sun"] = 0

        # Solar radiation quality (supporting signal)
        rad_val = dni if dni else direct_rad
        if rad_val > 600:
            breakdown["radiation"] = 8
            conditions_parts.append(f"strong direct sunlight ({int(round(rad_val))} W/m\u00b2)")
        elif rad_val >= 300:
            breakdown["radiation"] = 4
            conditions_parts.append(f"moderate direct sunlight ({int(round(rad_val))} W/m\u00b2)")
        else:
            breakdown["radiation"] = 0

        # Cloud cover (weighted by layer — low clouds block sun most)
        effective_cloud = (cloud_low * 1.0) + (cloud_mid * 0.5) + (cloud_high * 0.15)
        effective_cloud = min(effective_cloud, 100)
        if effective_cloud < 20:
            breakdown["clouds"] = 5
            conditions_parts.append("clear skies")
        elif effective_cloud < 40:
            breakdown["clouds"] = 3
            conditions_parts.append("partly cloudy")
        elif effective_cloud < 60:
            breakdown["clouds"] = 1
        else:
            breakdown["clouds"] = -2
            conditions_parts.append("overcast")

        # Temperature comfort
        if 60 <= app_temp <= 75:
            breakdown["temp"] = 10
        elif (50 <= app_temp <= 59) or (76 <= app_temp <= 82):
            breakdown["temp"] = 5
        elif 32 <= app_temp < 50:
            breakdown["temp"] = 1
            conditions_parts.append("cold")
        elif app_temp < 32:
            breakdown["temp"] = -3
            conditions_parts.append("below freezing")
        elif app_temp > 82:
            breakdown["temp"] = -2
            conditions_parts.append("hot")
        else:
            breakdown["temp"] = 0

        # Wind
        if wind_speed < 10:
            breakdown["wind"] = 3
        elif wind_speed > 20:
            breakdown["wind"] = -3
            conditions_parts.append("windy")
        else:
            breakdown["wind"] = 0

        # Precipitation risk
        if precip_prob > 30:
            breakdown["rain"] = -5
            conditions_parts.append(f"{precip_prob}% chance of rain")
        elif precip_prob > 10:
            breakdown["rain"] = -2
        else:
            breakdown["rain"] = 0

        # UV index (reward ideal vitamin D range, penalize extremes)
        if 3 <= uv_index <= 6:
            breakdown["uv"] = 3
        elif uv_index > 8:
            breakdown["uv"] = -5
        elif uv_index < 3:
            breakdown["uv"] = -1
        else:
            breakdown["uv"] = 0

        # Humidity + heat combo
        if rel_humid > 75 and app_temp > 75:
            breakdown["humidity"] = -3
        else:
            breakdown["humidity"] = 0

        # Visibility
        if visibility is not None:
            vis_km = visibility / 1000
            if vis_km >= 20:
                breakdown["visibility"] = 2
            elif vis_km < 5:
                breakdown["visibility"] = -3
                conditions_parts.append("low visibility")
            else:
                breakdown["visibility"] = 0
        else:
            breakdown["visibility"] = 0

        score = sum(breakdown.values())

        # Format time
        time_str_val = dt.strftime("%I:%M %p").lstrip("0")
        if dt.date() == now_local.date():
            formatted_time = f"Today at {time_str_val}"
        else:
            formatted_time = f"{dt.strftime('%A, %b %d')} at {time_str_val}"

        # Format conditions naturally
        if len(conditions_parts) == 1:
            cond_str = conditions_parts[0] + "."
        elif len(conditions_parts) == 2:
            cond_str = " and ".join(conditions_parts) + "."
        else:
            cond_str = ", ".join(conditions_parts[:-1]) + f", and {conditions_parts[-1]}."

        scored_hours.append({
            "date": dt.date(),
            "time": formatted_time,
            "score": score,
            "breakdown": breakdown,
            "raw": {
                "temp": int(round(app_temp)),
                "sunshine_min": int(round(sunshine_min)),
                "radiation": int(round(rad_val)),
                "cloud_eff": int(round(effective_cloud)),
                "wind": round(wind_speed, 1),
                "uv": round(uv_index, 1),
                "precip_prob": precip_prob,
                "visibility_km": round((visibility or 0) / 1000, 1),
                "humidity": rel_humid,
            },
            "conditions": cond_str,
        })

    scored_hours.sort(key=lambda x: x["score"], reverse=True)

    if days == 1:
        return scored_hours[:3]

    # For multi-day: return the best hour per day, ordered by date
    best_by_day = {}
    for hour in scored_hours:
        d = hour["date"]
        if d not in best_by_day:
            best_by_day[d] = hour
    return [best_by_day[d] for d in sorted(best_by_day)]
