from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.hybrid import search


router = APIRouter()


# Configuration
CANDIDATE_LIMIT = 30
GROUP_RESULT_LIMIT = 10

SEMANTIC_WEIGHT = 0.9
KEYWORD_WEIGHT = 0.1
RRF_K = 3


# Request body
class GroupPreferences(BaseModel):
    preferences: list[str] = Field(
        min_length=2,
        max_length=10
    )


# Calculate weighted relevance for an individual movie
def calculate_movie_score(movie):

    semantic_rank = movie.get("semantic_rank")
    keyword_rank = movie.get("keyword_rank")

    semantic_score = 0
    keyword_score = 0

    if semantic_rank is not None:
        semantic_score = (
            SEMANTIC_WEIGHT / (RRF_K + semantic_rank)
        )

    if keyword_rank is not None:
        keyword_score = (
            KEYWORD_WEIGHT / (RRF_K + keyword_rank)
        )

    return semantic_score + keyword_score


# Combine recommendations across group members
def rank_group(recommendation_lists):

    candidates = {}
    group_size = len(recommendation_lists)

    for movies in recommendation_lists:

        for movie in movies:

            movie_id = movie["id"]

            if movie_id not in candidates:
                candidates[movie_id] = {
                    "movie": movie,
                    "support": 0,
                    "total_score": 0
                }

            score = calculate_movie_score(movie)

            candidates[movie_id]["support"] += 1
            candidates[movie_id]["total_score"] += score

    # Calculate average relevance across the entire group
    for item in candidates.values():

        item["group_score"] = (
            item["total_score"] / group_size
        )

    # Rank by relevance first, then member support
    ranked_movies = sorted(
        candidates.values(),
        key=lambda item: (
            -item["group_score"],
            -item["support"],
            item["movie"]["id"]
        )
    )

    return ranked_movies[:GROUP_RESULT_LIMIT]


# Generate group recommendations
@router.post("/groups/recommendations")
def get_group_recommendations(
    request: GroupPreferences,
    db: Session = Depends(get_db)
):

    recommendation_lists = []

    for preference in request.preferences:

        preference = preference.strip()

        if not preference or len(preference) > 500:
            raise HTTPException(
                status_code=422,
                detail="Preferences must contain 1 to 500 characters."
            )

        movies = search(
            query=preference,
            genre=None,
            mode="hybrid",
            limit=CANDIDATE_LIMIT,
            db=db
        )

        recommendation_lists.append(movies)

    # Calculate group recommendations
    ranked_movies = rank_group(recommendation_lists)

    group_size = len(request.preferences)

    results = []

    for item in ranked_movies:

        movie = item["movie"]

        results.append({
            "id": movie["id"],
            "title": movie["title"],
            "description": movie["description"],
            "rating": movie["rating"],
            "poster_path": movie["poster_path"],
            "member_support": item["support"],
            "group_size": group_size,
            "group_score": round(
                item["group_score"], 5
            ),
            "coverage_percentage": round(
                (item["support"] / group_size) * 100,
                2
            )
        })

    return {
        "group_size": group_size,
        "recommendations": results
    }