import asyncio
import json

import httpx
from fastapi import HTTPException, status

from ..cache import cache_get, cache_set
from ..config import settings

OMDB_BASE_URL = "https://www.omdbapi.com"
SEARCH_CACHE_TTL = 3600  # 1 hour
MAX_RESULTS = 5

_http_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            base_url=OMDB_BASE_URL,
            timeout=httpx.Timeout(10.0, connect=5.0),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
    return _http_client


async def close_http_client() -> None:
    global _http_client
    if _http_client is not None and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None


def _clean_na(value: str | None) -> str | None:
    if not value or value == "N/A":
        return None
    return value


def _parse_rating(value: str | None) -> int | None:
    cleaned = _clean_na(value)
    if cleaned is None:
        return None
    try:
        return int(float(cleaned))
    except ValueError:
        return None


def _format_movie(item: dict, detail: dict | None = None) -> dict:
    src = detail or item
    return {
        "title": item.get("Title") or src.get("Title", ""),
        "director": _clean_na(src.get("Director")),
        "release_year": item.get("Year") or src.get("Year", ""),
        "rating": _parse_rating(src.get("imdbRating")),
        "img_url": _clean_na(item.get("Poster") or src.get("Poster")),
        "genres": _clean_na(src.get("Genre")) or "",
    }


async def _fetch_details(
    client: httpx.AsyncClient, imdb_id: str, api_key: str
) -> dict:
    try:
        resp = await client.get("/", params={"i": imdb_id, "apikey": api_key})
        resp.raise_for_status()
        data = resp.json()
        return data if data.get("Response") == "True" else {}
    except httpx.HTTPError:
        return {}


async def search_omdb_movies(query: str) -> list[dict]:
    api_key = settings.omdb_api_key.strip()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OMDB_API_KEY is not configured in .env",
        )

    normalized = query.strip().lower()
    cache_key = f"omdb:search:{normalized}"

    cached = await cache_get(cache_key)
    if cached is not None:
        try:
            return json.loads(cached)
        except json.JSONDecodeError:
            pass

    client = get_http_client()
    resp = await client.get(
        "/", params={"s": query, "type": "movie", "apikey": api_key}
    )
    resp.raise_for_status()
    data = resp.json()

    if data.get("Response") != "True":
        return []

    items = data.get("Search", [])[:MAX_RESULTS]
    details = await asyncio.gather(
        *(_fetch_details(client, item["imdbID"], api_key) for item in items)
    )
    results = [_format_movie(item, detail) for item, detail in zip(items, details)]

    await cache_set(cache_key, json.dumps(results), SEARCH_CACHE_TTL)
    return results
