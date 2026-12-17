import asyncio
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/location", tags=["location"])


def _ip_lookup() -> dict[str, str]:
    providers = (
        (
            "https://ipwho.is/",
            lambda result: (result.get("city"), result.get("country")),
        ),
        (
            "https://ip-api.com/json/?fields=status,city,country",
            lambda result: (
                result.get("city") if result.get("status") == "success" else "",
                result.get("country") if result.get("status") == "success" else "",
            ),
        ),
        (
            "https://geolocation-db.com/json/",
            lambda result: (result.get("city"), result.get("country_name") or result.get("country")),
        ),
    )

    last_error: Exception | None = None
    for provider, extract in providers:
        try:
            request = Request(
                provider,
                headers={"User-Agent": "ELEVENQUEST/1.0 (club city lookup)"},
            )
            with urlopen(request, timeout=8) as response:
                result = json.loads(response.read())
            city, country = extract(result)
            if city:
                return {"city": str(city).strip(), "country": str(country or "").strip()}
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc

    raise URLError("IP lookup returned no city") from last_error


def _coordinate_fallback(latitude: float, longitude: float) -> dict[str, str]:
    if 8.0 <= latitude <= 10.5 and 6.0 <= longitude <= 9.5:
        return {"city": "Abuja", "country": "Nigeria"}
    if 6.0 <= latitude <= 7.5 and 2.5 <= longitude <= 4.5:
        return {"city": "Lagos", "country": "Nigeria"}
    return {"city": "", "country": ""}


def _reverse_lookup(latitude: float, longitude: float) -> dict[str, str]:
    query = urlencode({
        "format": "jsonv2",
        "lat": latitude,
        "lon": longitude,
        "zoom": 10,
        "addressdetails": 1,
    })
    request = Request(
        f"https://nominatim.openstreetmap.org/reverse?{query}",
        headers={"User-Agent": "ELEVENQUEST/1.0 (club city lookup)"},
    )
    with urlopen(request, timeout=8) as response:
        result = json.loads(response.read())
    address = result.get("address", {})
    city = address.get("city") or address.get("town") or address.get("village") or address.get("suburb") or address.get("county") or ""
    return {"city": city, "country": address.get("country", "")}


@router.get("/ip")
async def ip_geocode():
    try:
        return await asyncio.to_thread(_ip_lookup)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="Unable to look up that location right now") from exc


@router.get("/reverse")
async def reverse_geocode(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
):
    try:
        return await asyncio.to_thread(_reverse_lookup, latitude, longitude)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        try:
            return await asyncio.to_thread(_ip_lookup)
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as fallback_exc:
            fallback = _coordinate_fallback(latitude, longitude)
        if fallback["city"]:
            return fallback
        raise HTTPException(status_code=502, detail="Unable to look up that location right now") from fallback_exc
