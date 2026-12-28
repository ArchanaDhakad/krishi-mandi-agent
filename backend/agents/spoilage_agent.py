import os
import math
import requests
from dotenv import load_dotenv

load_dotenv()
WEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()

def get_route_temperature(location: str) -> tuple:
    if WEATHER_API_KEY:
        try:
            url = f"http://openweathermap.org{WEATHER_API_KEY}&units=metric"
            res = requests.get(url, timeout=5).json()
            return float(res["main"]["temp"]), "🟢 लाइव मौसम: OpenWeatherMap"
        except Exception:
            pass
    return 31.0, "🟡 औसत क्षेत्रीय तापमान (31°C)"

def calculate_spoilage_and_profit(extracted: dict, mandi_rates: list) -> list:
    crop = extracted.get("crop", "Tomato")
    qty_kg = float(extracted.get("quantity_kg", 500))
    location = extracted.get("location", "उज्जैन")
    shelf_life = float(extracted.get("shelf_life_days", 3))

    temp_c, weather_source = get_route_temperature(location)
    results = []

    perishable_crops = {"Tomato": 1.5, "Onion": 0.6, "Potato": 0.5, "Soybean": 0.1, "Wheat": 0.05}
    crop_factor = perishable_crops.get(crop.capitalize(), 0.8)

    # डायनामिक वाहन क्षमता (1,00,000 kg जैसी बड़ी मात्रा के लिए 10-टन के बड़े ट्रक)
    if qty_kg <= 1500:
        vehicles_needed = 1
        rate_per_km = 22.0
        vehicle_label = "1 छोटा पिकअप वाहन"
    elif qty_kg <= 5000:
        vehicles_needed = math.ceil(qty_kg / 3500.0)
        rate_per_km = 38.0
        vehicle_label = f"{vehicles_needed} आयशर/मध्यम ट्रक"
    else:
        vehicles_needed = math.ceil(qty_kg / 10000.0)  # 10 टन प्रति बड़ा ट्रक
        rate_per_km = 65.0
        vehicle_label = f"{vehicles_needed} बड़े ट्रक (10-टन क्षमता)"

    for m in mandi_rates:
        price = float(m["price_per_kg"])
        dist_km = float(m["distance_km"])
        hours = float(m["travel_hours"])

        gross_revenue = round(price * qty_kg, 2)
        solo_transport_cost = round(dist_km * rate_per_km * vehicles_needed, 2)

        heat_multiplier = 1.4 if temp_c > 34 else 1.0
        spoilage_pct = min(35.0, round((hours * 2.0 * crop_factor * heat_multiplier) / max(1.0, shelf_life / 2), 1))
        spoilage_loss = round(gross_revenue * (spoilage_pct / 100.0), 2)

        net_profit_solo = round(gross_revenue - solo_transport_cost - spoilage_loss, 2)

        results.append({
            "mandi": m["mandi"],
            "price_per_kg": price,
            "distance_km": dist_km,
            "travel_hours": hours,
            "temperature_c": temp_c,
            "vehicle_info": vehicle_label,
            "data_source": m.get("data_source", "प्रमाणित मंडी दर"),
            "weather_source": weather_source,
            "gross_revenue": gross_revenue,
            "solo_transport_cost": solo_transport_cost,
            "spoilage_pct": spoilage_pct,
            "spoilage_loss": spoilage_loss,
            "net_profit_solo": net_profit_solo
        })

    results.sort(key=lambda x: x["net_profit_solo"], reverse=True)
    return results