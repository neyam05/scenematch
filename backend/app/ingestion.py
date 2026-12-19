import asyncio
import httpx

from sqlalchemy import text
from app.database import SessionLocal
from app.tmdb import fetch_movie_page, fetch_all_genres


# Retrieve genres and store them in PostgreSQL
async def ingest_genres():
    async with httpx.AsyncClient(timeout=15.0) as client:
        genres = await fetch_all_genres(client)

    with SessionLocal.begin() as db:
        for genre in genres:
            db.execute(
                text("""
                    INSERT INTO genres (id, name)
                    VALUES (:id, :name)
                    ON CONFLICT (id)
                    DO UPDATE SET name = EXCLUDED.name
                """),
                {
                    "id": genre["id"],
                    "name": genre["name"]
                }
            )

    print(f"Successfully processed {len(genres)} genres.")


# Transform TMDB movie data into our database format
def transform_movie(movie):
    return {
        "id": movie["id"],
        "title": movie["title"],
        "description": movie.get("overview"),
        "rating": movie.get("vote_average"),
        "release_date": movie.get("release_date") or None,
        "poster_path": movie.get("poster_path"),
        "genre_ids": movie["genre_ids"]
    }


# Insert or update a movie in PostgreSQL
def insert_movie(db, movie):
    db.execute(
        text("""
            INSERT INTO movies (
                id,
                title,
                description,
                rating,
                release_date,
                poster_path
            )
            VALUES (
                :id,
                :title,
                :description,
                :rating,
                :release_date,
                :poster_path
            )
            ON CONFLICT (id)
            DO UPDATE SET
                title = EXCLUDED.title,
                description = EXCLUDED.description,
                rating = EXCLUDED.rating,
                release_date = EXCLUDED.release_date,
                poster_path = EXCLUDED.poster_path
        """),
        movie
    )


# Synchronize movie-genre relationships
def insert_movie_genres(db, movie):

    # Remove outdated genre associations for this movie
    db.execute(
        text("""
            DELETE FROM movie_genres
            WHERE movie_id = :movie_id
        """),
        {"movie_id": movie["id"]}
    )

    for genre_id in movie["genre_ids"]:
        db.execute(
            text("""
                INSERT INTO movie_genres (movie_id, genre_id)
                VALUES (:movie_id, :genre_id)
                ON CONFLICT (movie_id, genre_id)
                DO NOTHING
            """),
            {
                "movie_id": movie["id"],
                "genre_id": genre_id
            }
        )


# Extract, transform and load movies
async def ingest_movies():
    all_movies = {}

    async with httpx.AsyncClient(timeout=15.0) as client:

        for page in range(1, 26):
            print(f"Fetching page {page}...")

            movies = await fetch_movie_page(client, page)

            for movie in movies:
                transformed_movie = transform_movie(movie)
                all_movies[movie["id"]] = transformed_movie

    print(f"Unique movies retrieved: {len(all_movies)}")
    print("Inserting movies into PostgreSQL...")

    with SessionLocal.begin() as db:
        for movie in all_movies.values():
            insert_movie(db, movie)
            insert_movie_genres(db, movie)

    print(f"Successfully processed {len(all_movies)} movies.")


# Run the complete ingestion pipeline
async def main():
    await ingest_genres()
    await ingest_movies()

    print("Data ingestion complete!")


if __name__ == "__main__":
    asyncio.run(main())