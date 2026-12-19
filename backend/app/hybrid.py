import re

from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text

from app.database import get_db
from app.embeddings import generate_embedding


router = APIRouter()


# Convert natural-language queries into flexible keyword searches
def build_keyword_query(query: str):
    stop_words = {
        "a", "an", "the", "and", "or", "but",
        "with", "about", "in", "on", "at", "of",
        "for", "to", "from", "by", "is", "are",
        "movie", "movies", "film", "films",
        "involving", "suitable", "set", "i",
        "want", "something", "that", "it"
    }

    words = re.findall(r"\b\w+\b", query.lower())

    keywords = [
        word for word in words
        if word not in stop_words
    ]

    # Remove duplicate keywords
    keywords = list(dict.fromkeys(keywords))

    if not keywords:
        return ""

    return " OR ".join(keywords)


# Construct SQL based on the selected search algorithm
def search_sql(mode):

    distance = (
        "m.embedding <=> CAST(:v AS vector)"
        if mode != "keyword"
        else "NULL::float8"
    )

    lexical = (
        """
        CASE
            WHEN m.search_vector @@ q.terms
            THEN ts_rank(m.search_vector, q.terms)
        END
        """
        if mode != "semantic"
        else "NULL::real"
    )

    query = (
        """
        CROSS JOIN (
            SELECT websearch_to_tsquery(
                'english', :q
            ) AS terms
        ) q
        """
        if mode != "semantic"
        else ""
    )

    return text(f"""
        WITH scores AS (
            SELECT
                m.id,
                {distance} AS distance,
                {lexical} AS relevance

            FROM movies m

            {query}

            WHERE CAST(:genre AS text) IS NULL

            OR EXISTS (
                SELECT 1
                FROM movie_genres mg
                JOIN genres g
                    ON g.id = mg.genre_id
                WHERE mg.movie_id = m.id
                AND LOWER(g.name) = LOWER(:genre)
            )
        ),

        ranked AS (
            SELECT
                id,

                CASE
                    WHEN distance IS NOT NULL THEN
                        RANK() OVER (
                            ORDER BY distance ASC NULLS LAST
                        )
                END AS semantic_rank,

                CASE
                    WHEN relevance IS NOT NULL THEN
                        RANK() OVER (
                            ORDER BY relevance DESC NULLS LAST
                        )
                END AS keyword_rank

            FROM scores
        ),

        fused AS (
            SELECT
                id,
                semantic_rank,
                keyword_rank,

                COALESCE(
                    1.0 / (60 + semantic_rank),
                    0
                )

                +

                COALESCE(
                    1.0 / (60 + keyword_rank),
                    0
                )

                AS score

            FROM ranked

            WHERE semantic_rank IS NOT NULL
            OR keyword_rank IS NOT NULL
        )

        SELECT
            m.id,
            m.title,
            m.description,
            m.rating,
            m.poster_path,
            f.semantic_rank,
            f.keyword_rank,
            CAST(f.score AS float8) AS rrf_score

        FROM fused f

        JOIN movies m
            ON m.id = f.id

        ORDER BY f.score DESC, m.id

        LIMIT :n
    """)


# Hybrid movie search endpoint
@router.get("/movies/hybrid-search")
def search(
    query: str = Query(min_length=1, max_length=500),
    genre: str | None = None,
    mode: Literal[
        "semantic",
        "keyword",
        "hybrid"
    ] = "hybrid",
    limit: int = Query(default=5, ge=1, le=50),
    db=Depends(get_db)
):

    if not query.strip():
        raise HTTPException(
            status_code=422,
            detail="Enter a search query"
        )

    params = {
        "genre": (genre or "").strip() or None,
        "n": limit
    }

    # Generate semantic embedding
    if mode != "keyword":
        params["v"] = str(
            generate_embedding(query.strip()).tolist()
        )

    # Generate flexible keyword query
    if mode != "semantic":
        params["q"] = build_keyword_query(query)

    # Execute search
    result = db.execute(
        search_sql(mode),
        params
    )

    movies = result.mappings().all()

    return [dict(movie) for movie in movies]