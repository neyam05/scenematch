from fastapi import FastAPI, HTTPException

app = FastAPI(title="SceneMatch API")
genres = ["Action", "Comedy", "Horror", "Romance", "Thriller", "Sci-Fi"]

@app.get("/")
def read_root():
    return {"message": "Welcome to SceneMatch!"}

@app.get("/genres")
def get_genres():
    return {"genres": genres}

@app.get("/genres/{genre_id}")
def get_genre(genre_id: int):
    if not 0 <= genre_id < len(genres):
        raise HTTPException(status_code=404, detail="Genre not found")

    return {"genre": genres[genre_id]}

@app.get("/movies")
def get_movies(genre: str | None = None, max_runtime: int | None = None):
    return {"genre": genre, "max_runtime": max_runtime}

