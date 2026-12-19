from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv
import httpx
import os

load_dotenv()

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
TMDB_BASE_URL = "https://api.themoviedb.org/3"

app = FastAPI(title="SceneMatch API")

genres = ["Action", "Comedy", "Horror", "Romance", "Thriller", "Sci-Fi"]


# Reusable TMDB helper function
async def fetch_movies(endpoint: str, params: dict | None = None):
    headers = {
        "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{TMDB_BASE_URL}{endpoint}",
            headers=headers,
            params=params
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail="Failed to retrieve movies"
        )

    data = response.json()
    movies = []

    for movie in data["results"]:
        movies.append({
            "title": movie["title"],
            "description": movie["overview"],
            "rating": movie["vote_average"]
        })

    return movies


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to SceneMatch!"}


# Retrieve all genres
@app.get("/genres")
def get_genres():
    return {"genres": genres}


# Retrieve a specific genre
@app.get("/genres/{genre_id}")
def get_genre(genre_id: int):
    if not 0 <= genre_id < len(genres):
        raise HTTPException(status_code=404, detail="Genre not found")

    return {"genre": genres[genre_id]}


# Movie filters
@app.get("/movies")
def get_movies(genre: str | None = None, max_runtime: int | None = None):
    return {"genre": genre, "max_runtime": max_runtime}


# Retrieve popular movies
@app.get("/movies/popular")
async def get_popular_movies():
    return await fetch_movies("/movie/popular")


# Search movies by title
@app.get("/movies/search")
async def search_movies(query: str):
    return await fetch_movies("/search/movie", {"query": query})

# Retrieve top-rated movies
@app.get("/movies/top-rated")
async def get_top_rated_movies():
    return await fetch_movies("/movie/top_rated")