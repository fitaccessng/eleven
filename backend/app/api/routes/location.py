import asyncio
import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/location", tags=["location"])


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


@router.get("/reverse")
async def reverse_geocode(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
):
    try:
        return await asyncio.to_thread(_reverse_lookup, latitude, longitude)
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="Unable to look up that location right now") from exc
