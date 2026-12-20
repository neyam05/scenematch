import os
import time
import httpx

from fastapi import FastAPI, HTTPException, Depends
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.embeddings import generate_embedding
from fastapi import Query
from app.hybrid import router as hybrid_router
from app.group_matching import router as group_router
# from app.rooms import router as rooms_router

load_dotenv()

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")
TMDB_BASE_URL = "https://api.themoviedb.org/3"
genre_cache = {}
genre_cache_time = 0
CACHE_TTL = 3600

app = FastAPI(title="SceneMatch API")
app.include_router(hybrid_router)
app.include_router(group_router)
# app.include_router(rooms_router)


# Reusable helper function for retrieving movies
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


# Reusable helper function for retrieving genres
async def fetch_genres():
    global genre_cache, genre_cache_time

    current_time = time.monotonic()

    if genre_cache and current_time - genre_cache_time < CACHE_TTL:
        print("Cache hit")
        return genre_cache

    print("Cache miss")

    headers = {
        "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{TMDB_BASE_URL}/genre/movie/list",
            headers=headers
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail="Failed to retrieve genres"
        )

    data = response.json()
    genres = {}

    for genre in data["genres"]:
        genres[genre["name"]] = genre["id"]

    genre_cache = genres
    genre_cache_time = time.monotonic()

    return genre_cache


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to SceneMatch!"}


# Retrieve all available movie genres
@app.get("/genres")
async def get_genres():
    genres = await fetch_genres()
    return {"genres": genres}


# Retrieve a specific genre by name
@app.get("/genres/{genre_name}")
async def get_genre(genre_name: str):
    genres = await fetch_genres()

    genre_id = genres.get(genre_name.title())

    if genre_id is None:
        raise HTTPException(
            status_code=404,
            detail="Genre not found"
        )

    return {
        "genre": genre_name.title(),
        "id": genre_id
    }


# Movie filters (to be implemented)
@app.get("/movies")
async def get_movies(genre: str | None = None, max_runtime: int | None = None):
    params = {}

    if genre:
        genres = await fetch_genres()
        genre_id = genres.get(genre.title())

        if genre_id is None:
            raise HTTPException(
                status_code=404,
                detail="Genre not found"
            )

        params["with_genres"] = genre_id

    if max_runtime is not None:
        if max_runtime <= 0:
            raise HTTPException(
                status_code=400,
                detail="Runtime must be positive"
            )

        params["with_runtime.lte"] = max_runtime

    return await fetch_movies("/discover/movie", params)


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

@app.get("/db/movies")
def get_database_movies(db: Session = Depends(get_db)):
    result = db.execute(text("SELECT * FROM movies"))
    movies = result.mappings().all()

    return [dict(movie) for movie in movies]

# AI-powered semantic movie search
@app.get("/movies/semantic-search")
def semantic_search(
    query: str = Query(min_length=1, max_length=500),
    limit: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db)
):
    # Convert the user's query into an embedding
    query_embedding = generate_embedding(query)

    # Find movies with the most similar embeddings
    result = db.execute(
        text("""
            SELECT
                id,
                title,
                description,
                rating,
                release_date,
                poster_path,
                1 - (embedding <=> CAST(:embedding AS vector))
                    AS similarity
            FROM movies
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> CAST(:embedding AS vector)
            LIMIT :limit
        """),
        {
            "embedding": str(query_embedding.tolist()),
            "limit": limit
        }
    )

    movies = result.mappings().all()

    return [
        {
            "id": movie["id"],
            "title": movie["title"],
            "description": movie["description"],
            "rating": movie["rating"],
            "release_date": movie["release_date"],
            "poster_path": movie["poster_path"],
            "similarity": round(movie["similarity"], 4)
        }
        for movie in movies
    ]

    # Keyword-based movie search
@app.get("/movies/keyword-search")
def keyword_search(
    query: str = Query(min_length=1, max_length=500),
    limit: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db)
):
    result = db.execute(
        text("""
            SELECT
                id,
                title,
                description,
                rating,
                release_date,
                poster_path,
                ts_rank(
                    search_vector,
                    plainto_tsquery('english', :query)
                ) AS keyword_score
            FROM movies
            WHERE search_vector @@
                plainto_tsquery('english', :query)
            ORDER BY keyword_score DESC, id
            LIMIT :limit
        """),
        {
            "query": query,
            "limit": limit
        }
    )

    movies = result.mappings().all()

    return [
        {
            "id": movie["id"],
            "title": movie["title"],
            "description": movie["description"],
            "rating": movie["rating"],
            "release_date": movie["release_date"],
            "poster_path": movie["poster_path"],
            "keyword_score": round(movie["keyword_score"], 4)
        }
        for movie in movies
    ]