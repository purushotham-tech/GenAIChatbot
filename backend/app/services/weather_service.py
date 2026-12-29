
import httpx


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


async def get_weather(city: str, country: str | None = None):

    city = city.strip()

    if country:
        country = country.strip()

    city_aliases = {
        "bangalore": "Bengaluru",
        "bombay": "Mumbai",
        "madras": "Chennai",
        "calcutta": "Kolkata"
    }

    city = city_aliases.get(city.lower(), city)

    async with httpx.AsyncClient(timeout=15) as client:

        # Step 1: Search for cities worldwide
        geo_response = await client.get(
            GEOCODING_URL,
            params={
                "name": city,
                "count": 10,
                "language": "en",
                "format": "json"
            }
        )

        geo_response.raise_for_status()

        geo_data = geo_response.json()

        if not geo_data.get("results"):
            return {
                "success": False,
                "message": f"City '{city}' not found."
            }

        results = geo_data["results"]

        # Step 2: Find exact city matches
        exact_matches = [
            item for item in results
            if item["name"].lower() == city.lower()
        ]

        if not exact_matches:
            return {
                "success": False,
                "message": f"Exact city '{city}' not found."
            }

        # Step 3: Remove duplicate country entries
        unique_cities = {}

        for item in exact_matches:
            country_code = item.get("country_code")

            if country_code not in unique_cities:
                unique_cities[country_code] = item

        # Step 4: Select city using country if provided
        if country:

            matching_city = next(
                (
                    item for item in unique_cities.values()
                    if (
                        item.get("country", "").lower() == country.lower()
                        or item.get("country_code", "").lower() == country.lower()
                    )
                ),
                None
            )

            if matching_city is None:
                return {
                    "success": False,
                    "message": (
                        f"City '{city}' was not found in "
                        f"country '{country}'."
                    )
                }

        else:

            # Step 5: Ask for country if city is ambiguous
            if len(unique_cities) > 1:
                return {
                    "success": False,
                    "ambiguous": True,
                    "city": city,
                    "options": [
                        {
                            "city": item["name"],
                            "country": item.get("country"),
                            "country_code": item.get("country_code")
                        }
                        for item in unique_cities.values()
                    ]
                }

            matching_city = next(iter(unique_cities.values()))

        latitude = matching_city["latitude"]
        longitude = matching_city["longitude"]

        # Step 6: Get current weather
        weather_response = await client.get(
            WEATHER_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "precipitation,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "timezone": "auto"
            }
        )

        weather_response.raise_for_status()

        weather_data = weather_response.json()

        current = weather_data["current"]

        # Step 7: Return weather information
        return {
            "success": True,
            "city": matching_city["name"],
            "country": matching_city.get("country"),
            "country_code": matching_city.get("country_code"),
            "temperature": current["temperature_2m"],
            "feels_like": current["apparent_temperature"],
            "humidity": current["relative_humidity_2m"],
            "precipitation": current["precipitation"],
            "wind_speed": current["wind_speed_10m"],
            "weather_code": current["weather_code"],
            "time": current["time"],
            "timezone": weather_data.get("timezone")
        }
