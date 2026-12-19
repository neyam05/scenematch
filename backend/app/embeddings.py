import numpy as np

from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from app.database import SessionLocal


# Load pretrained embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")


# Generate an embedding from text
def generate_embedding(text: str):
    return model.encode(text, normalize_embeddings=True)


# Calculate cosine similarity
def cosine_similarity(vector_a, vector_b):
    dot_product = np.dot(vector_a, vector_b)

    magnitude_a = np.linalg.norm(vector_a)
    magnitude_b = np.linalg.norm(vector_b)

    return dot_product / (magnitude_a * magnitude_b)


# Generate and store movie embeddings
def store_movie_embeddings():

    # Retrieve movies without embeddings
    with SessionLocal() as db:
        result = db.execute(
            text("""
                SELECT id, title, description
                FROM movies
                WHERE embedding IS NULL
                AND description IS NOT NULL
                AND TRIM(description) != ''
            """)
        )

        movies = result.mappings().all()

    if not movies:
        print("No new movies to process.")
        return

    print(f"Generating embeddings for {len(movies)} movies...")

    # Combine movie titles and descriptions
    descriptions = [
        f"{movie['title']}. {movie['description']}"
        for movie in movies
    ]

    # Generate embeddings in batches
    embeddings = model.encode(
        descriptions,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    # Store embeddings in PostgreSQL
    with SessionLocal.begin() as db:
        for movie, embedding in zip(movies, embeddings):
            db.execute(
                text("""
                    UPDATE movies
                    SET embedding = CAST(:embedding AS vector)
                    WHERE id = :id
                """),
                {
                    "embedding": str(embedding.tolist()),
                    "id": movie["id"]
                }
            )

    print(f"Successfully stored {len(movies)} embeddings.")


if __name__ == "__main__":
    store_movie_embeddings()