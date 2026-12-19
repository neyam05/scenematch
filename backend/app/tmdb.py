import os
import httpx
from dotenv import load_dotenv

load_dotenv()

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
TMDB_BASE_URL = "https://api.themoviedb.org/3"


# Retrieve a page of popular movies
async def fetch_movie_page(client: httpx.AsyncClient, page: int):
    headers = {
        "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
    }

    response = await client.get(
        f"{TMDB_BASE_URL}/movie/popular",
        headers=headers,
        params={"page": page}
    )

    response.raise_for_status()

    data = response.json()

    return data["results"]


# Retrieve all available movie genres
async def fetch_all_genres(client: httpx.AsyncClient):
    headers = {
        "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
    }

    response = await client.get(
        f"{TMDB_BASE_URL}/genre/movie/list",
        headers=headers
    )

    response.raise_for_status()

    data = response.json()

    return data["genres"]