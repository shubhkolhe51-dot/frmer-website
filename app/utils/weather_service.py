"""
Real-Time Micro-Weather Service powered by Open-Meteo API for Maharashtra.
Provides live temperature, humidity, wind speed, 4-hour rainfall forecast,
hourly visual timeline, and dynamic Marathi/English spraying advisories.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.data.mock_data import DISTRICTS, TALUKAS, VILLAGES

IST_TZ = timezone(timedelta(hours=5, minutes=30))

# Exact coordinates (lat, lon, english_name, marathi_name) for all implemented talukas
TALUKA_COORDS: Dict[str, Tuple[float, float, str, str]] = {
    # Nashik District
    "tal-malegaon": (20.5579, 74.5089, "Malegaon", "मालेगाव"),
    "tal-nandgaon": (20.3106, 74.6560, "Nandgaon", "नांदगाव"),
    "tal-chandwad": (20.3270, 74.2460, "Chandwad", "चांदवड"),
    "tal-niphad": (20.0757, 74.1066, "Niphad", "निफाड"),
    "tal-yeola": (20.0422, 74.4892, "Yeola", "येवला"),
    "tal-sinnar": (19.8452, 73.9985, "Sinnar", "सिन्नर"),
    "tal-kalwan": (20.4932, 74.0273, "Kalwan", "कळवण"),
    "tal-satana": (20.5944, 74.2055, "Baglan (Satana)", "बागलाण (सटाणा)"),
    # Pune District
    "tal-pune-city": (18.5204, 73.8567, "Pune City", "पुणे शहर"),
    "tal-haveli": (18.5204, 73.9300, "Haveli", "हवेली"),
    "tal-khed": (18.8551, 73.8842, "Khed (Rajgurunagar)", "खेड (राजगुरुनगर)"),
    "tal-baramati": (18.1506, 74.5768, "Baramati", "बारामती"),
    "tal-junnar": (19.2089, 73.8744, "Junnar", "जुन्नर"),
    "tal-shirur": (18.8266, 74.3746, "Shirur", "शिरूर"),
    "tal-indapur": (18.1130, 75.0265, "Indapur", "इंदापूर"),
    "tal-daund": (18.4648, 74.5812, "Daund", "दौंड"),
    "tal-mawal": (18.7580, 73.5040, "Mawal", "मावळ"),
    "tal-ambegaon": (19.0419, 73.8371, "Ambegaon", "आंबेगाव"),
    "tal-purandhar": (18.3428, 74.0315, "Purandhar (Saswad)", "पुरंदर (सासवड)"),
    "tal-bhor": (18.1489, 73.8414, "Bhor", "भोर"),
    "tal-mulshi": (18.5008, 73.5137, "Mulshi (Paud)", "मुळशी (पौड)"),
    "tal-velhe": (18.2932, 73.6350, "Velhe (Rajgad)", "वेल्हे (राजगड)"),
    # Jalna District
    "tal-jalna": (19.8347, 75.8816, "Jalna", "जालना"),
    "tal-bhokardan": (20.2464, 75.7740, "Bhokardan", "भोकरदन"),
    "tal-jafrabad": (20.1945, 76.0067, "Jafrabad", "जाफ्राबाद"),
    "tal-badnapur": (19.8658, 75.7196, "Badnapur", "बदनापूर"),
    "tal-ambad": (19.6137, 75.7883, "Ambad", "अंबड"),
    "tal-ghansawangi": (19.5142, 75.9963, "Ghansawangi", "घनसावंगी"),
    "tal-partur": (19.5917, 76.2156, "Partur", "परतूर"),
    "tal-mantha": (19.6435, 76.3771, "Mantha", "मंठा"),
}

# Coordinates for all 36 districts in Maharashtra
DISTRICT_COORDS: Dict[str, Tuple[float, float, str, str]] = {
    "dist-nashik": (19.9975, 73.7898, "Nashik", "नाशिक"),
    "dist-pune": (18.5204, 73.8567, "Pune", "पुणे"),
    "dist-ahmednagar": (19.0948, 74.7480, "Ahilyanagar", "अहिल्यानगर"),
    "dist-solapur": (17.6599, 75.9064, "Solapur", "सोलापूर"),
    "dist-satara": (17.6805, 74.0183, "Satara", "सातारा"),
    "dist-kolhapur": (16.7050, 74.2433, "Kolhapur", "कोल्हापूर"),
    "dist-sangli": (16.8524, 74.5815, "Sangli", "सांगली"),
    "dist-aurangabad": (19.8762, 75.3433, "Chhatrapati Sambhajinagar", "छत्रपती संभाजीनगर"),
    "dist-jalna": (19.8347, 75.8816, "Jalna", "जालना"),
    "dist-latur": (18.4088, 76.5604, "Latur", "लातूर"),
    "dist-nanded": (19.1383, 77.3210, "Nanded", "नांदेड"),
    "dist-parbhani": (19.2608, 76.7748, "Parbhani", "परभणी"),
    "dist-hingoli": (19.7174, 77.1494, "Hingoli", "हिंगोली"),
    "dist-beed": (18.9891, 75.7601, "Beed", "बीड"),
    "dist-osmanabad": (18.1861, 76.0419, "Dharashiv", "धाराशिव"),
    "dist-nagpur": (21.1458, 79.0882, "Nagpur", "नागपूर"),
    "dist-wardha": (20.7453, 78.6022, "Wardha", "वर्धा"),
    "dist-bhandara": (21.1777, 79.6570, "Bhandara", "भंडारा"),
    "dist-gondia": (21.4624, 80.2210, "Gondia", "गोंदिया"),
    "dist-chandrapur": (19.9615, 79.2961, "Chandrapur", "चंद्रपूर"),
    "dist-gadchiroli": (20.1849, 80.0033, "Gadchiroli", "गडचिरोली"),
    "dist-amravati": (20.9320, 77.7523, "Amravati", "अमरावती"),
    "dist-akola": (20.7002, 77.0082, "Akola", "अकोला"),
    "dist-buldhana": (20.5293, 76.1842, "Buldhana", "बुलढाणा"),
    "dist-washim": (20.1119, 77.1310, "Washim", "वाशीम"),
    "dist-yavatmal": (20.3899, 78.1307, "Yavatmal", "यवतमाळ"),
    "dist-dhule": (20.9042, 74.7749, "Dhule", "धुळे"),
    "dist-nandurbar": (21.3702, 74.2409, "Nandurbar", "नंदुरबार"),
    "dist-jalgaon": (21.0077, 75.5626, "Jalgaon", "जळगाव"),
    "dist-raigad": (18.5158, 73.1822, "Raigad", "रायगड"),
    "dist-ratnagiri": (16.9902, 73.3120, "Ratnagiri", "रत्नागिरी"),
    "dist-sindhudurg": (16.3492, 73.5594, "Sindhudurg", "सिंधुदुर्ग"),
    "dist-thane": (19.2183, 72.9781, "Thane", "ठाणे"),
    "dist-palghar": (19.6967, 72.7699, "Palghar", "पालघर"),
    "dist-mumbai-city": (19.0760, 72.8777, "Mumbai City", "मुंबई शहर"),
    "dist-mumbai-suburban": (19.1136, 72.8697, "Mumbai Suburban", "मुंबई उपनगर"),
}

_WEATHER_CACHE: Dict[Tuple[float, float], Tuple[float, Dict[str, Any]]] = {}
_GEOCODE_CACHE: Dict[str, Optional[Tuple[float, float]]] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_TTL_SECONDS = 300  # 5 minutes cache for real-time balance & fast response


def _find_village_info(taluka_id: str, village_id: Optional[str]) -> Optional[Dict[str, Any]]:
    if not village_id:
        return None
    for v in VILLAGES.get(taluka_id, []):
        if v.get("id") == village_id:
            return v
    return None


def _geocode_maharashtra_place(place_name: str, near_lat: float, near_lon: float) -> Optional[Tuple[float, float]]:
    """Lookup precise lat/lon for a village in Maharashtra using Open-Meteo Geocoding API."""
    clean_name = place_name.split("(")[0].split("[")[0].strip()
    if not clean_name:
        return None

    with _CACHE_LOCK:
        if clean_name.lower() in _GEOCODE_CACHE:
            return _GEOCODE_CACHE[clean_name.lower()]

    result: Optional[Tuple[float, float]] = None
    try:
        query = urllib.parse.urlencode({"name": clean_name, "count": 5, "countryCode": "IN"})
        url = f"https://geocoding-api.open-meteo.com/v1/search?{query}"
        req = urllib.request.Request(url, headers={"User-Agent": "KrishiMitra/1.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("results", []):
                if item.get("admin1") == "Maharashtra":
                    lat = float(item["latitude"])
                    lon = float(item["longitude"])
                    # Ensure within ~1.5 degrees (~160 km) of the taluka center to avoid same-name villages elsewhere
                    if abs(lat - near_lat) <= 1.5 and abs(lon - near_lon) <= 1.5:
                        result = (lat, lon)
                        break
    except Exception:
        result = None

    with _CACHE_LOCK:
        _GEOCODE_CACHE[clean_name.lower()] = result
    return result


def resolve_coordinates(
    taluka_id: str,
    village_id: Optional[str] = None,
    district_id: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> Tuple[float, float, str, str]:
    """Resolve (lat, lon, label_en, label_mr) from explicit GPS, taluka, village, or district."""
    if lat is not None and lon is not None:
        return (lat, lon, "Your GPS Location", "तुमचे GPS ठिकाण")

    tal_info = TALUKA_COORDS.get(taluka_id)
    if district_id and district_id in DISTRICT_COORDS and not tal_info:
        base_lat, base_lon, label_en, label_mr = DISTRICT_COORDS[district_id]
    elif tal_info:
        base_lat, base_lon, label_en, label_mr = tal_info
    else:
        # Try finding taluka in TALUKAS across all districts
        found_dist = None
        found_tal_name = taluka_id
        for d_id, t_list in TALUKAS.items():
            for t in t_list:
                if t.get("id") == taluka_id:
                    found_dist = d_id
                    found_tal_name = t.get("name", taluka_id)
                    break
        if found_dist and found_dist in DISTRICT_COORDS:
            base_lat, base_lon, _, _ = DISTRICT_COORDS[found_dist]
            label_en, label_mr = found_tal_name, found_tal_name
        else:
            base_lat, base_lon, label_en, label_mr = TALUKA_COORDS["tal-malegaon"]

    village_info = _find_village_info(taluka_id, village_id)
    if village_info:
        v_name = village_info.get("name", "")
        v_mr = village_info.get("marathi_name", v_name)
        geocoded = _geocode_maharashtra_place(v_name, base_lat, base_lon)
        if geocoded:
            return (geocoded[0], geocoded[1], f"{v_name}, {label_en}", f"{v_mr}, {label_mr}")
        return (base_lat, base_lon, f"{v_name}, {label_en}", f"{v_mr}, {label_mr}")

    return (base_lat, base_lon, label_en, label_mr)


def _classify_weather_code(code: int, is_day: int = 1, precip: float = 0.0) -> Tuple[str, str, str]:
    """Map WMO weather code to (condition_type, material_icon, title_mr)."""
    if precip >= 0.3 or code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        return ("RAINY", "rainy", "🌧️ पाऊस / सरी (Rain / Showers)")
    if code in (95, 96, 99):
        return ("RAINY", "rainy", "⛈️ मेघगर्जनेसह पाऊस (Thunderstorm)")
    if code in (3, 45, 48):
        return ("CLOUDY", "cloud", "☁️ ढगाळ वातावरण (Cloudy / Overcast)")
    if code == 2:
        icon = "partly_cloudy_day" if is_day else "nights_stay"
        return ("PARTLY_CLOUDY", icon, "⛅ अंशतः ढगाळ (Partly Cloudy)")
    if code == 1:
        icon = "wb_sunny" if is_day else "nights_stay"
        title = "☀️ मुख्यतः निरभ्र (Mostly Clear)" if is_day else "🌙 निरभ्र रात्र (Clear Night)"
        return ("SUNNY", icon, title)
    icon = "wb_sunny" if is_day else "nights_stay"
    title = "☀️ लखलखते ऊन (Clear Sunny Sky)" if is_day else "🌙 स्वच्छ व निरभ्र रात्र (Clear Sky)"
    return ("SUNNY", icon, title)


def _build_advisory(
    location_en: str,
    location_mr: str,
    temp_c: float,
    rain_4h_mm: float,
    current_rain_mm: float,
    wind_kmh: float,
) -> Tuple[str, str, str]:
    """Generate real-time Marathi & English pesticide spraying safety advisory."""
    if current_rain_mm >= 0.2 or rain_4h_mm >= 1.0:
        return (
            "RAIN_WARNING",
            f"⚠️ फवारणी टाळा ({location_mr}): पुढील ४ तासांत {rain_4h_mm:.1f} mm पावसाची शक्यता आहे. कीटकनाशक किंवा औषध फवारणी केल्यास पाण्याने धुऊन जाऊ शकते.",
            f"DO NOT SPRAY in {location_en}: {rain_4h_mm:.1f} mm rainfall expected in the next 4 hours. Avoid pesticide spraying to prevent wash-off.",
        )
    if wind_kmh >= 15.0:
        return (
            "WIND_CAUTION",
            f"⚠️ वाऱ्याचा वेग जास्त ({wind_kmh:.1f} km/h - {location_mr}): वाऱ्यामुळे औषध वाहून जाऊ शकते. फवारणी करताना विशेष काळजी घ्या किंवा शांत वेळ निवडा.",
            f"WIND CAUTION in {location_en}: Wind speed is {wind_kmh:.1f} km/h. Spray only during calm early morning or evening hours to prevent drift.",
        )
    if temp_c >= 36.0:
        return (
            "WIND_CAUTION",
            f"🌡️ कडक तापमान ({temp_c:.1f}°C - {location_mr}): दुपारच्या उन्हात फवारणी टाळा. सकाळी ९ पूर्वी किंवा संध्याकाळी ५ नंतर फवारणी करा.",
            f"HIGH HEAT CAUTION in {location_en}: {temp_c:.1f}°C. Avoid midday spraying; prefer early morning or late evening.",
        )
    return (
        "SAFE",
        f"✅ फवारणीस अत्यंत अनुकूल हवामान ({location_mr}): तापमान {temp_c:.1f}°C आणि वारा {wind_kmh:.1f} km/h शांत आहे. आपण फवारणी करू शकता.",
        f"SAFE TO SPRAY in {location_en}: Live weather is clear ({temp_c:.1f}°C, wind {wind_kmh:.1f} km/h). Optimal conditions for spraying.",
    )


def _fetch_open_meteo_raw(lat: float, lon: float) -> Optional[Dict[str, Any]]:
    cache_key = (round(lat, 2), round(lon, 2))
    now_ts = time.time()
    with _CACHE_LOCK:
        cached = _WEATHER_CACHE.get(cache_key)
        if cached and (now_ts - cached[0]) < _CACHE_TTL_SECONDS:
            return cached[1]

    params = urllib.parse.urlencode({
        "latitude": f"{lat:.4f}",
        "longitude": f"{lon:.4f}",
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,rain,weather_code,wind_speed_10m",
        "hourly": "temperature_2m,precipitation,weather_code,wind_speed_10m,is_day",
        "timezone": "Asia/Kolkata",
        "forecast_days": 2,
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "KrishiMitra/1.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    with _CACHE_LOCK:
        _WEATHER_CACHE[cache_key] = (now_ts, data)
    return data


def _format_hourly_forecast(hourly: Dict[str, Any], now_ist: datetime) -> Tuple[List[Dict[str, str]], float]:
    times: List[str] = hourly.get("time", [])
    temps: List[float] = hourly.get("temperature_2m", [])
    precips: List[float] = hourly.get("precipitation", [])
    codes: List[int] = hourly.get("weather_code", [])
    is_days: List[int] = hourly.get("is_day", [])

    current_hour_prefix = now_ist.strftime("%Y-%m-%dT%H:00")
    start_idx = 0
    for idx, t_str in enumerate(times):
        if t_str >= current_hour_prefix:
            start_idx = idx
            break

    # Next 4-hour cumulative precipitation
    rain_4h = 0.0
    for i in range(start_idx, min(start_idx + 4, len(precips))):
        rain_4h += float(precips[i] or 0.0)

    # Pick 6 slots spaced every 3 hours starting from current hour
    slots: List[Dict[str, str]] = []
    for step in range(6):
        idx = start_idx + step * 3
        if idx >= len(times):
            break
        dt = datetime.fromisoformat(times[idx])
        time_label = dt.strftime("%I:%M %p")
        t_val = float(temps[idx]) if idx < len(temps) else 28.0
        p_val = float(precips[idx] or 0.0) if idx < len(precips) else 0.0
        c_val = int(codes[idx]) if idx < len(codes) else 0
        day_flag = int(is_days[idx]) if idx < len(is_days) else (1 if 6 <= dt.hour < 19 else 0)
        _, icon, _ = _classify_weather_code(c_val, day_flag, p_val)
        slots.append({
            "time": time_label,
            "icon": icon,
            "temp": f"{t_val:.1f}°C",
            "rain": f"{p_val:.1f} mm",
        })

    return slots, round(rain_4h, 1)


def get_realtime_weather(
    taluka_id: str = "tal-malegaon",
    village_id: Optional[str] = None,
    district_id: Optional[str] = None,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
) -> Dict[str, Any]:
    """Return real-time weather payload matching Krishi Mitra frontend & API contract."""
    resolved_lat, resolved_lon, label_en, label_mr = resolve_coordinates(
        taluka_id=taluka_id,
        village_id=village_id,
        district_id=district_id,
        lat=lat,
        lon=lon,
    )
    now_ist = datetime.now(IST_TZ)

    try:
        raw = _fetch_open_meteo_raw(resolved_lat, resolved_lon)
        if not raw or "current" not in raw:
            raise ValueError("Missing current block in Open-Meteo response")

        curr = raw["current"]
        hourly = raw.get("hourly", {})

        temp_c = round(float(curr.get("temperature_2m", 28.0)), 1)
        feels_like_c = round(float(curr.get("apparent_temperature", temp_c)), 1)
        humidity = int(round(float(curr.get("relative_humidity_2m", 55))))
        curr_rain = round(float(curr.get("precipitation", curr.get("rain", 0.0)) or 0.0), 1)
        wind_kmh = round(float(curr.get("wind_speed_10m", 10.0)), 1)
        wmo_code = int(curr.get("weather_code", 0))
        is_day = int(curr.get("is_day", 1))

        hourly_slots, rain_4h_mm = _format_hourly_forecast(hourly, now_ist)
        if curr_rain > rain_4h_mm:
            rain_4h_mm = curr_rain

        cond_type, icon, title_mr = _classify_weather_code(wmo_code, is_day, curr_rain)
        status_code, advisory_mr, advisory_en = _build_advisory(
            label_en, label_mr, temp_c, rain_4h_mm, curr_rain, wind_kmh
        )

        # Format observation time from Open-Meteo (or current IST time)
        obs_time_str = curr.get("time")
        try:
            obs_dt = datetime.fromisoformat(obs_time_str) if obs_time_str else now_ist
            formatted_updated = obs_dt.strftime("%d %b %Y, %I:%M %p IST")
        except Exception:
            formatted_updated = now_ist.strftime("%d %b %Y, %I:%M %p IST")

        return {
            "taluka_id": taluka_id,
            "village_id": village_id,
            "location_label": label_en,
            "latitude": round(resolved_lat, 4),
            "longitude": round(resolved_lon, 4),
            "temperature_celsius": temp_c,
            "feels_like_celsius": feels_like_c,
            "humidity_percent": humidity,
            "rainfall_forecast_mm": rain_4h_mm,
            "wind_speed_kmh": wind_kmh,
            "last_updated_time": formatted_updated,
            "condition_type": cond_type,
            "weather_icon": icon,
            "condition_title_mr": title_mr,
            "spraying_safety_advisory_marathi": advisory_mr,
            "spraying_safety_advisory": advisory_en,
            "status_code": status_code,
            "hourly_forecast": hourly_slots,
            "is_live": True,
            "source": "Open-Meteo Live Weather",
        }
    except Exception as exc:
        print(f"Open-Meteo live weather fallback ({taluka_id}): {exc}")
        fallback_slots = []
        for step in range(6):
            slot_dt = now_ist + timedelta(hours=step * 3)
            slot_icon = "wb_sunny" if 6 <= slot_dt.hour < 19 else "nights_stay"
            fallback_slots.append({
                "time": slot_dt.strftime("%I:%M %p"),
                "icon": slot_icon,
                "temp": "29.0°C",
                "rain": "0.0 mm",
            })
        return {
            "taluka_id": taluka_id,
            "village_id": village_id,
            "location_label": label_en,
            "latitude": round(resolved_lat, 4),
            "longitude": round(resolved_lon, 4),
            "temperature_celsius": 29.0,
            "feels_like_celsius": 29.5,
            "humidity_percent": 50,
            "rainfall_forecast_mm": 0.0,
            "wind_speed_kmh": 9.5,
            "last_updated_time": f"{now_ist.strftime('%d %b %Y, %I:%M %p')} (Offline Cache)",
            "condition_type": "SUNNY",
            "weather_icon": "wb_sunny" if 6 <= now_ist.hour < 19 else "nights_stay",
            "condition_title_mr": "☀️ निरभ्र हवामान (Estimated Clear)",
            "spraying_safety_advisory_marathi": f"फवारणीस अनुकूल वातावरण ({label_mr}). इंटरनेट जोडणी तपासल्यानंतर ताजे हवामान दिसेल.",
            "spraying_safety_advisory": f"Estimated clear weather in {label_en}. Reconnect for live Open-Meteo satellite updates.",
            "status_code": "SAFE",
            "hourly_forecast": fallback_slots,
            "is_live": False,
            "source": "Offline Fallback",
        }
