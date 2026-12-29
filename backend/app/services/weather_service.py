
import asyncio
import time

import httpx


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Cache durations
WEATHER_CACHE_TTL = 600       # 10 minutes
GEOCODING_CACHE_TTL = 86400   # 24 hours

# In-memory caches
weather_cache = {}
geocoding_cache = {}


async def make_request(client, url, params, max_retries=3):
    """
    Make an HTTP request with retry handling
    for rate limits and temporary server errors.
    """

    for attempt in range(max_retries):

        response = await client.get(url, params=params)

        if response.status_code == 429 or response.status_code >= 500:

            if attempt == max_retries - 1:
                response.raise_for_status()

            retry_after = response.headers.get("Retry-After")

            try:
                delay = float(retry_after) if retry_after else 2 ** (attempt + 1)
            except ValueError:
                delay = 2 ** (attempt + 1)

            await asyncio.sleep(min(delay, 15))
            continue

        response.raise_for_status()
        return response

    raise RuntimeError("Maximum API retry attempts exceeded.")


def get_cached_data(cache, key):
    """Return cached data if it is still valid."""

    cached = cache.get(key)

    if cached is None:
        return None

    data, expires_at = cached

    if time.monotonic() >= expires_at:
        cache.pop(key, None)
        return None

    return data


def set_cached_data(cache, key, data, ttl):
    """Store data in cache."""

    cache[key] = (
        data,
        time.monotonic() + ttl
    )


async def get_city_coordinates(client, city, country=None):
    """Find city coordinates with geocoding cache."""

    cache_key = (city.lower(), country.lower() if country else None)

    cached = get_cached_data(geocoding_cache, cache_key)

    if cached is not None:
        return cached

    geo_response = await make_request(
        client,
        GEOCODING_URL,
        {
            "name": city,
            "count": 10,
            "language": "en",
            "format": "json"
        }
    )

    geo_data = geo_response.json()

    if not geo_data.get("results"):
        return {
            "success": False,
            "message": f"City '{city}' not found."
        }

    results = geo_data["results"]

    exact_matches = [
        item for item in results
        if item["name"].lower() == city.lower()
    ]

    if not exact_matches:
        return {
            "success": False,
            "message": f"Exact city '{city}' not found."
        }

    unique_cities = {}

    for item in exact_matches:
        country_code = item.get("country_code")

        if country_code not in unique_cities:
            unique_cities[country_code] = item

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

    set_cached_data(
        geocoding_cache,
        cache_key,
        matching_city,
        GEOCODING_CACHE_TTL
    )

    return matching_city


async def get_weather(city: str, country: str | None = None):

    city = city.strip()

    if not city:
        return {
            "success": False,
            "message": "Please provide a city name."
        }

    if country:
        country = country.strip()

    city_aliases = {
        "bangalore": "Bengaluru",
        "bombay": "Mumbai",
        "madras": "Chennai",
        "calcutta": "Kolkata"
    }

    city = city_aliases.get(city.lower(), city)

    try:

        async with httpx.AsyncClient(timeout=20) as client:

            # Step 1: Get city coordinates
            matching_city = await get_city_coordinates(
                client,
                city,
                country
            )

            if matching_city.get("success") is False:
                return matching_city

            latitude = matching_city["latitude"]
            longitude = matching_city["longitude"]

            # Step 2: Check weather cache
            weather_key = (
                round(latitude, 4),
                round(longitude, 4)
            )

            cached_weather = get_cached_data(
                weather_cache,
                weather_key
            )

            if cached_weather is not None:

                result = cached_weather.copy()

                result["city"] = matching_city["name"]
                result["country"] = matching_city.get("country")
                result["country_code"] = matching_city.get("country_code")
                result["cached"] = True

                return result

            # Step 3: Fetch current weather
            weather_response = await make_request(
                client,
                WEATHER_URL,
                {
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

            weather_data = weather_response.json()

            current = weather_data["current"]

            result = {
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
                "timezone": weather_data.get("timezone"),
                "cached": False
            }

            # Step 4: Cache successful weather response
            set_cached_data(
                weather_cache,
                weather_key,
                result,
                WEATHER_CACHE_TTL
            )

            return result

    except httpx.HTTPStatusError as error:

        print(
            f"Weather API HTTP error: "
            f"{error.response.status_code} - {error}"
        )

        return {
            "success": False,
            "message": (
                "Weather service is temporarily unavailable. "
                "Please try again later."
            )
        }

    except httpx.RequestError as error:

        print(f"Weather API connection error: {error}")

        return {
            "success": False,
            "message": "Unable to connect to the weather service."
        }

    except Exception as error:

        print(f"Weather service error: {error}")

        return {
            "success": False,
            "message": "Unable to retrieve weather information."
        }
